"""
공공데이터 레시피 가져오기 : python manage.py load_recipes

  식약처 「조리식품의 레시피 DB」(식품안전나라 오픈API) 에서 레시피를 받아 Recipe 테이블에 저장해요.
  같은 레시피(원본 번호 RCP_SEQ)는 다시 실행해도 새로 만들지 않고 내용만 고쳐요.

  준비 : 식품안전나라(www.foodsafetykorea.go.kr) 회원가입 → 오픈API → 인증키 신청
         → manage.py 옆 .env 파일에  FOODSAFETY_API_KEY=발급받은키  한 줄 추가

  사용 예
    python manage.py load_recipes                 # 1~1000번 가져오기 (100건씩 10번 호출)
    python manage.py load_recipes --end 200       # 1~200번만
    python manage.py load_recipes --start 1001 --end 1200
    python manage.py load_recipes --key 인증키    # .env 대신 직접 넣기
    python manage.py load_recipes --sample        # 인증키 없이, 테스트용 예시 1건으로 동작 확인
"""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from cook.models import Recipe
from cook.recipe_api import fetch, to_recipe_fields

SAMPLE_ROW = {   # 인증키 없이 흐름만 확인하는 예시 (API 응답과 같은 모양)
    'RCP_SEQ': 'SAMPLE-1', 'RCP_NM': '새우 두부 계란찜', 'RCP_WAY2': '찌기', 'RCP_PAT2': '반찬', 'INFO_ENG': '220',
    'HASH_TAG': '연두부', 'ATT_FILE_NO_MAIN': '', 'ATT_FILE_NO_MK': '',
    'RCP_PARTS_DTLS': '새우두부계란찜\n연두부 75g(3/4모), 칵테일새우 20g(5마리), 달걀 30g(1/2개), 생크림 13g(1큰술), 설탕 5g(1작은술), 무염버터 5g(1작은술)\n고명\n시금치 10g(3장)',
    'MANUAL01': '1. 손질된 새우를 끓는 물에 데쳐 건진다.a', 'MANUAL02': '2. 연두부, 달걀, 생크림, 설탕에 녹인 무염버터를 믹서에 넣고 간 뒤 체에 거른다.b',
    'MANUAL03': '3. 그릇에 2를 붓고 김이 오른 찜기에 넣고 중불로 10분 찐다.c', 'MANUAL04': '4. 데친 새우와 시금치를 올려 마무리한다.',
}


class Command(BaseCommand):
    help = '식약처 조리식품 레시피 DB(공공데이터)에서 레시피를 가져와 저장합니다.'

    def add_arguments(self, parser):
        parser.add_argument('--start', type=int, default=1, help='시작 번호 (기본 1)')
        parser.add_argument('--end', type=int, default=1000, help='끝 번호 (기본 1000)')
        parser.add_argument('--chunk', type=int, default=100, help='한 번에 받을 건수 (최대 1000)')
        parser.add_argument('--key', default='', help='인증키 (없으면 .env 의 FOODSAFETY_API_KEY)')
        parser.add_argument('--sample', action='store_true', help='인증키 없이 예시 1건으로 테스트')

    def handle(self, *args, **o):
        if o['sample']:
            rows_iter = [[SAMPLE_ROW]]
            self.stdout.write('예시 데이터 1건으로 테스트합니다 (--sample).')
        else:
            key = o['key'] or settings.FOODSAFETY_API_KEY
            if not key:
                raise CommandError('인증키가 없어요. .env 에 FOODSAFETY_API_KEY=키 를 넣거나 --key 로 알려 주세요. (테스트만 하려면 --sample)')
            rows_iter = self.pages(key, o['start'], o['end'], max(1, min(1000, o['chunk'])))

        made = updated = skipped = 0
        for rows in rows_iter:
            for row in rows:
                fields = to_recipe_fields(row)
                if not fields['name']:
                    skipped += 1
                    continue
                _, created = Recipe.objects.update_or_create(source_id=str(row.get('RCP_SEQ', '')), defaults=fields)
                made += created
                updated += not created
        self.stdout.write(self.style.SUCCESS(f'완료 : 새로 저장 {made}건 · 갱신 {updated}건 · 건너뜀 {skipped}건 (전체 레시피 {Recipe.objects.count()}개)'))

    def pages(self, key, start, end, chunk):
        """start ~ end 를 chunk 건씩 나눠서 호출 (중간에 오류가 나면 그때까지 받은 건 저장됨)"""
        s = start
        while s <= end:
            e = min(end, s + chunk - 1)
            self.stdout.write(f'{s} ~ {e}번 요청 중...')
            try:
                total, rows = fetch(key, s, e)
            except RuntimeError as err:
                raise CommandError(f'API 오류 : {err}')
            except OSError as err:
                raise CommandError(f'인터넷 연결 오류 : {err}')
            self.stdout.write(f'  → {len(rows)}건 받음 (API 전체 {total}건)')
            yield rows
            if not rows or (total and e >= total):
                break
            s = e + 1
