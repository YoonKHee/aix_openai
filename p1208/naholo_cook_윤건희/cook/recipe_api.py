"""
식약처 「조리식품의 레시피 DB」(식품안전나라 오픈API COOKRCP01) → 우리 Recipe 모델로 바꾸는 도구
  python manage.py load_recipes 가 이 파일의 함수를 씀

  요청 주소 : http://openapi.foodsafetykorea.go.kr/api/{인증키}/COOKRCP01/json/{시작번호}/{끝번호}
             (한 번에 최대 1000건, 하루 호출 제한 1000회)

  응답 한 건(row)에서 쓰는 항목
    RCP_SEQ 일련번호 · RCP_NM 메뉴명 · RCP_WAY2 조리방법 · RCP_PAT2 요리종류
    INFO_ENG 열량 · HASH_TAG 해쉬태그 · ATT_FILE_NO_MAIN 이미지(소) · ATT_FILE_NO_MK 이미지(대)
    RCP_PARTS_DTLS 재료정보(글자) · MANUAL01 ~ MANUAL20 만드는 법 · RCP_NA_TIP 저감 조리법 TIP

  ★ 재료정보는 '연두부 75g(3/4모), 칵테일새우 20g(5마리)' 처럼 사람이 쓴 글이라
     규칙으로 최대한 나눠요 (완벽하지 않음). 재료 이름은 냉장고 인식 단어(seed_data.INGREDIENT_WORDS)로 맞춰서
     냉장고 사진 · 재료 입력 추천에서 일치율이 계산되게 해요.
"""
import json
import re
import urllib.request

from .seed_data import INGREDIENT_WORDS

API_URL = 'http://openapi.foodsafetykorea.go.kr/api/{key}/COOKRCP01/json/{start}/{end}'

# 같은 재료의 다른 이름 → 우리 단어 (★ 필요하면 추가)
SYNONYMS = {
    '달걀': '계란', '메추리알': '계란', '쇠고기': '소고기', '우둔살': '소고기', '홍두깨살': '소고기',
    '돈육': '돼지고기', '삼겹살': '돼지고기', '목살': '돼지고기', '앞다리살': '돼지고기',
    '닭가슴살': '닭고기', '닭다리살': '닭고기', '닭안심': '닭고기',
    '양송이': '버섯', '표고': '버섯', '느타리': '버섯', '팽이': '버섯', '새송이': '버섯',
    '쪽파': '대파', '실파': '대파', '깻잎': '깻잎', '청양고추': '고추', '홍고추': '고추', '풋고추': '고추',
    '방울토마토': '토마토', '알배기배추': '배추', '알배추': '배추', '숙주': '콩나물',
    '스파게티': '파스타면', '펜네': '파스타면', '참치': '참치캔', '햇반': '밥', '쌀밥': '밥', '현미밥': '밥',
    '배추김치': '김치', '묵은지': '김치', '슬라이스햄': '햄', '스팸': '햄',
}
ONE_CHAR = {'무', '밥'}   # 한 글자 단어는 다른 재료 이름 안에 섞이기 쉬워서 정확히 같을 때만 인정

# 양념 · 조미료 (집에 있다고 보고 추천 일치율에서 뺌)
SEASONINGS = ['소금', '설탕', '간장', '국간장', '진간장', '참기름', '들기름', '식용유', '올리브유', '포도씨유', '카놀라유',
              '후춧가루', '후추', '깨', '참깨', '통깨', '식초', '물엿', '올리고당', '꿀', '고추장', '된장', '쌈장', '고춧가루',
              '다진마늘', '다진 마늘', '다진생강', '생강', '맛술', '미림', '청주', '굴소스', '케첩', '마요네즈', '버터',
              '물', '육수', '다시마', '멸치', '전분', '녹말', '밀가루', '부침가루', '튀김가루', '빵가루', '파슬리']

NUM = r'(\d+(?:\.\d+)?(?:/\d+)?)'


def to_float(text):
    """'1/2' → 0.5, '1.5' → 1.5, 이상하면 0"""
    try:
        if '/' in text:
            a, b = text.split('/')
            return round(float(a) / float(b), 2)
        return float(text)
    except (ValueError, ZeroDivisionError):
        return 0


def canon(name):
    """재료 이름 → 냉장고 인식 단어로 맞추기 (없으면 원래 이름)"""
    n = name.replace(' ', '')
    for k, v in SYNONYMS.items():
        if k in n:
            return v
    for w in sorted(INGREDIENT_WORDS, key=len, reverse=True):   # 긴 단어부터 ('애호박' 이 '호박' 보다 먼저)
        if w in ONE_CHAR:
            if n == w:
                return w
        elif w in n:
            return w
    return name


def is_seasoning(name):
    n = name.replace(' ', '')
    return any(n == s.replace(' ', '') or n.endswith(s.replace(' ', '')) for s in SEASONINGS)


def parse_parts(text, menu_name=''):
    """
    재료정보 글 → (주재료 문자열, 양념 문자열)   형식 : '이름:양:단위, 이름:양:단위'
      예) '연두부 75g(3/4모), 달걀 30g(1/2개)\\n양념장 : 간장 5g(1작은술)'
          → ('두부:75:g, 계란:30:g', '간장:5:g')
    """
    main, sea, seen = [], [], {}          # seen : 이름 → (목록, 위치)
    title = menu_name.replace(' ', '')
    text = (text or '').replace('●', '\n').replace('•', '\n').replace('·', ',')
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if ':' in line:                         # '양념장 : 간장 5g' → 콜론 뒤만
            line = line.split(':', 1)[1]
        for tok in re.split(r',(?![^()]*\))', line):   # 괄호 안 쉼표는 나누지 않음
            tok = re.sub(r'\([^)]*\)', '', tok).strip()    # (3/4모) 같은 괄호 설명 지우기
            if not tok or tok.replace(' ', '') == title:   # 첫 줄의 요리 이름
                continue
            m = re.match(r'^(.+?)\s*' + NUM + r'\s*([a-zA-Z가-힣]*)', tok)
            if m:
                name, amount, unit = m.group(1).strip(), to_float(m.group(2)), m.group(3)
            else:
                name, amount, unit = tok, 0, ''
            name = re.sub(r'[,:\[\]]', ' ', name).strip()
            name = re.sub(r'\s*(약간|적당량|조금|소량|적당히|기호에\s*따라|넉넉히)$', '', name).strip()   # '깨 약간' → '깨'
            if not name or len(name) > 15 or re.fullmatch(r'[\d\W]+', name):
                continue
            if name.endswith(('재료', '양념', '양념장', '소스', '고명', '주재료', '부재료')) and not amount:
                continue                           # '주재료', '고명' 같은 소제목
            target = sea if is_seasoning(name) else main
            key = canon(name) if target is main else name
            item = f'{key}:{amount:g}:{unit}' if amount else f'{key}::{unit}'
            if key in seen:                      # 같은 재료가 또 나오면, 양이 적힌 쪽으로 바꾸기
                lst, i = seen[key]
                if amount and lst[i].split(':')[1] == '':
                    lst[i] = item
                continue
            seen[key] = (target, len(target))
            target.append(item)
    return ', '.join(main), ', '.join(sea)


def parse_steps(row):
    """MANUAL01 ~ MANUAL20 → 한 줄에 한 단계 (앞 번호 '1. ' 과 끝의 a · b 표시 지우기)"""
    steps = []
    for i in range(1, 21):
        s = (row.get(f'MANUAL{i:02d}') or '').strip()
        if not s:
            continue
        s = re.sub(r'^\d+\s*[.)]\s*', '', s)
        s = re.sub(r'[a-zA-Z]$', '', s).strip()
        steps.append(s.replace('\n', ' '))
    return steps


def to_recipe_fields(row):
    """API 한 건 → Recipe 모델에 넣을 값 dict"""
    name = (row.get('RCP_NM') or '').strip()
    ing, sea = parse_parts(row.get('RCP_PARTS_DTLS', ''), name)
    steps = parse_steps(row)
    n = len(steps)
    tag = (row.get('HASH_TAG') or '').strip()
    summary = f'#{tag} · ' if tag else ''
    summary += f"{row.get('RCP_WAY2', '').strip()} · {row.get('RCP_PAT2', '').strip()}"
    return {
        'name': name[:50],
        'category': (row.get('RCP_PAT2') or '기타').strip()[:10],
        'summary': summary.strip(' ·')[:100],
        'kcal': int(to_float(row.get('INFO_ENG') or '0')),
        'minutes': min(60, max(10, n * 5)),          # API 에 조리 시간이 없어서 단계 수로 어림 (단계당 5분)
        'level': '쉬움' if n <= 4 else '보통' if n <= 7 else '어려움',
        'ingredients': ing or name,
        'seasonings': sea,
        'steps': '\n'.join(steps) or '만드는 법 정보가 없습니다.',
        'image_url': (row.get('ATT_FILE_NO_MK') or row.get('ATT_FILE_NO_MAIN') or '').strip()[:300],
    }


def fetch(key, start, end, timeout=30):
    """API 호출 → (전체 건수, row 목록). 오류면 RuntimeError (메시지에 식약처 오류 코드)"""
    url = API_URL.format(key=key, start=start, end=end)
    with urllib.request.urlopen(url, timeout=timeout) as res:   # requests.get(url).json() 과 같은 역할
        raw = res.read().decode('utf-8')
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        raise RuntimeError('JSON 이 아닌 응답이 왔어요. 인증키를 확인해 주세요: ' + raw[:200])
    body = data.get('COOKRCP01') or {}
    result = body.get('RESULT') or data.get('RESULT') or {}
    code, msg = result.get('CODE', ''), result.get('MSG', '')
    if code == 'INFO-200':           # 해당하는 데이터가 없음
        return int(body.get('total_count') or 0), []
    if code and code != 'INFO-000':
        raise RuntimeError(f'{code} {msg}')
    return int(body.get('total_count') or 0), body.get('row') or []
