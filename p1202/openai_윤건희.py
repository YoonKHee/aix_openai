# [ 과제 ]
# 요리재료 이미지를 입력하면요리 추천 2개이상[요리추천] / [요리제목], [요리재료], [요리시간], [요리순서]
# Pydantic , 모데레이션 
# 활용파일 : openai_윤건희.py, 응답이미지 캡쳐 result.jpeg/png - openai_윤건희.zip

#----------------------------------------------------------------------------------------------------------
import os
import time
from pathlib import Path
from dotenv import load_dotenv
from anthropic import Anthropic
import anthropic
import sys
import base64
from urllib.parse import urlparse
from pydantic import BaseModel, Field
#----------------------------------------------------------------------------------------------------------
# 1. 파일 불러오기
LAB_DIR = Path(__file__).resolve().parent
load_dotenv()
api_key = os.getenv('anthropic_api_key')
# print(api_key)
#----------------------------------------------------------------------------------------------------------
# 2. client 생성
client = Anthropic(api_key=api_key)
#----------------------------------------------------------------------------------------------------------
# 모델 전달 설정
model = 'claude-haiku-5-5'
allowed_efforts = {'low','medium','high'} # 이미지 화질
allowed_details = {'auto','low','high','original'}
max_image_bytes = 5*1024*1024 # 최대 5MB
#----------------------------------------------------------------------------------------------------------
# pydantic : 출력 구조화
# 
class Recipe(BaseModel):
    title:str = Field(description='요리제목')
    ingredients :list[str] = Field(description='요리재료(사진에 없는 재료 "추가 필요"표시')
    cook_time : str = Field(description='요리시간(예:약 15분)')
    steps:list[str] = Field(description='요리순서 (짧고 간단하게)')

class RecipeResult(BaseModel):
    found_ingredients:list[str] = Field(description='사진에서 확인된 재료')
    recipes:list[Recipe] = Field(description='추천요리 최대 3개')

class ModerationResult(BaseModel):
    is_food_image: bool = Field(description='요리관련 사진이면 true, 사진에 있는 재료 손질하는 주방도구는 허용')
    is_safe : bool = Field(description='폭력,선정성,혐오 등 부적절한 내용이 없으면 True')
    reason : str = Field(description='판단이유 한줄')
#----------------------------------------------------------------------------------------------------------
# instructions, prompt
system_instructions = '''당신은 재료 사진을 보고 요리를 추천하는 요리 전문가입니다.
사진에서 확인되는 재료를 중심으로, 쉽게 만들 수 있는 요리를 추천합니다.
사진에 없는 재료는 '추가 필요'라고 표시하고, 대체 재료가 있으면 함께 적습니다.
재료가 상했는지, 먹어도 안전한지는 사진만으로 판단하지 않습니다.'''
analysis_prompt = '''
사진 속 요리재료를 확인하고, 그 재료로 만들 수 있는 요리를 2개 이상 추천해 주세요.
요리마다 요리제목, 요리재료, 요리시간, 요리순서를 작성합니다.
답변은 짧고 간결하게 합니다.
확실하지 않은 재료는 '(추정)'을 붙여 주세요.
'''.strip()
moderation_instructions = '''당신은 이미지 검수 담당자입니다.
이미지가 요리재료나 음식 사진인지, 부적절한 내용(폭력, 선정성, 혐오 등)이 있는지만 판단합니다. 단 재료손질중의 주방도구는 허용합니다.'''
moderation_prompt = '이 이미지가 요리재료 사진인지, 안전한 이미지인지 판단해 주세요.'
#---------------------------------------------------------------------------------------------------------
# 입력된 url 체크
def validate_web_url(image_url:str)-> str:
    cleaned_url = image_url.strip()
    if any(character.isspace() for character in cleaned_url):
        raise ValueError('URL에는 공백 포함할수 없습니다.')
    parsed = urlparse(cleaned_url)
    if parsed.scheme not in {'http','https'} or not parsed.netloc:
        raise ValueError('http,https로 시작하는 주소를 입력하세요')
    return cleaned_url

# 로컬 이미지 경로 체크
def resolve_local_path(raw_path:str) -> Path:
    cleaned_path = raw_path.strip().strip('')
    candidate = Path(cleaned_path).expanduser()
    if not candidate.is_absolute():
        candidate = LAB_DIR / candidate
    return candidate.resolve()

# 이미지 파일 형식 체크
def detect_image_mime(image_bytes:bytes) -> str:
    if image_bytes.startswith(b"\xff\xd8\xff"):
        return 'image/jpeg'                       # 클로드는 jpeg
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return 'image/png'
    if len(image_bytes) >= 12 and image_bytes.startswith(b'RIFF') and image_bytes[8:12] == b'WEBP':
        return 'image/webp'
    raise ValueError('실제 형식이 jpeg,png,webp가 아닙니다 제대로 된 이미지를 등록해주세요')
# 이미지 데이터url로 변환
def to_data_url(image_path:Path) -> str:
    image_size = image_path.stat().st_size
    if image_size == 0:
        raise ValueError('빈 이미지')
    if image_size > max_image_bytes:
        raise ValueError('최대크기 5MB')
    image_byte = image_path.read_bytes()
    mime_type = detect_image_mime(image_byte)
    encoded = base64.b64encode(image_byte).decode('ascii')
    return f'data:{mime_type};base64,{encoded}'
#---------------------------------------------------------------------------------------------------------
# 모더레이션
def moderate_image(image_block:dict) -> None:
    response = client.messages.parse(
        model = model,
        max_tokens= 2000,
        system = moderation_instructions,
        messages = [{
            'role':'user',
            'content':[image_block,{'type':'text','text':moderation_prompt}],
        }],
        output_format=ModerationResult,
    )
    # Claude가 안전 문제로 거절한 경우도 부적절한 이미지로 처리
    if response.stop_reason == 'refusal':
        raise ValueError('부적절한 이미지로 판단되어 분석할 수 없습니다.')

    result = response.parsed_output              # ModerationResult 객체
    if result is None:
        raise RuntimeError('모데레이션 결과를 받지 못했습니다.')
    if not result.is_safe:
        raise ValueError(f'부적절한 이미지입니다: {result.reason}')
    if not result.is_food_image:
        raise ValueError(f'요리재료 사진이 아닙니다: {result.reason}')
#---------------------------------------------------------------------------------------------------------
# 모델 전달
def analyze_image(image_source:str, effort:str, detail:str):
    started_at = time.perf_counter()
    if image_source.startswith('data:'):
        image_block = {'type':'image',
                        'source':{'type':'base64',
                        'media_type':image_source.split(';')[0].split(':')[1],
                        'data':image_source.split(',', 1)[1]}}
    else:
        image_block = {'type':'image', 'source':{'type':'url', 'url':image_source}}

    moderate_image(image_block)
    response = client.messages.parse(
        model = model,
        max_tokens = 5000,
        output_config = {'effort':effort},       # 추론수준 (오류 나면 이 줄 삭제)
        system = system_instructions,
        messages = [{
            'role':'user',
            'content':[image_block, {'type':'text','text':analysis_prompt}],
        }],
        output_format = RecipeResult,            # Pydantic 모델로 결과 받기
    )

    elapsed = time.perf_counter() - started_at

    # 정상종료가 되지 않았으면 에러처리
    if response.stop_reason not in ('end_turn','stop_sequence'):
        raise RuntimeError(f'응답완료 안됨:{response.stop_reason}')
    # 정상결과
    result = response.parsed_output
    if result is None:
        raise RuntimeError('응답결과 내용 없음')
    output_tokens = response.usage.output_tokens
    return result, elapsed, output_tokens
#--------------------------------------------------------------------------------------
# 출력 
def print_result(result:RecipeResult) -> None:
    print('\n[확인된재료]')
    print(', '.join(result.found_ingredients))

    print('\n[요리추천]')
    for number, recipe in enumerate(result.recipes, start=1):
        print(f'\n{number}.')
        print(f'[요리제목] {recipe.title}')
        print(f'[요리재료] {", ".join(recipe.ingredients)}')
        print(f'[요리시간] {recipe.cook_time}')
        print('[요리순서]')
        for step_number, step in enumerate(recipe.steps, start=1):
            print(f'  {step_number}. {step}')
#--------------------------------------------------------------------------------------
# 프로그램 시작
def main() -> None:
    try:
        mode = input('입력방식을 선택하세요.(url/file):').strip().lower()
        effort = input('추론수준을 선택하세요.(low/medium/high, 기본 medium):').strip().lower()
        detail = input('세부수준을 선택하세요.(auto/low/high/original, 기본 high):').strip().lower()
        effort = effort or 'medium'
        detail = detail or 'high'

        if effort not in allowed_efforts:
            raise ValueError(f'추론수준은 {allowed_efforts} 중 하나여야 합니다')
        if detail not in allowed_details:
            raise ValueError(f'세부수준은 {allowed_details} 중 하나여야 합니다')

        if mode == 'url':
            image_source = validate_web_url(input('이미지 url 입력:'))
        elif mode == 'file':
            image_path = resolve_local_path(input('로컬 이미지 경로 입력:'))
            image_source = to_data_url(image_path)
        else:
            raise ValueError('입력방식은 url 또는 file 만 가능합니다')

        result, elapsed, output_tokens = analyze_image(
            image_source=image_source,
            effort=effort,
            detail=detail,
        )

        print_result(result)
        print('\n[추론수준]', effort)
        print('[이미지 세부수준]', detail)
        print(f'[소요시간] {elapsed:.2f}초')
        print('[출력토큰(추론 포함)]', output_tokens)

    except Exception as e:
        print(f'에러코드 :{e}')
#--------------------------------------------------------------------------------------


# 현재파일을 직접 실행하면 main() 시작 / 다른 파일에서 import하면 실행 안 됨
if __name__ == '__main__':
    main()

# 