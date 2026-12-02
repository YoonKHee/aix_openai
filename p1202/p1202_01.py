# 이미지분석 - 이미지를 업로드 해서 어떤 이미지인지 분석하는 프로그램 구현
import os
import time
from pathlib import Path
from dotenv import load_dotenv
import anthropic
from anthropic import Anthropic # 클로드ai
import sys
#---------------------------------------
import base64 # 코드로 변환하는것
from urllib.parse import urlparse # url 분리



# 1. 파일 불러오기
LAB_DIR = Path(__file__).resolve().parent
load_dotenv()
api_key=os.getenv('anthropic_api_key')
# print(api_key)


# 2. client 생성
client = Anthropic(api_key=api_key)

# ----------------------------------------------------------------
# 모델 전달 설정
model = 'claude-haiku-5-5'
allowed_efforts = {'low','medium','high'} # 이미지 화질
allowed_details = {'auto','low','high','original'} # 이미지 분석난
max_image_bytes = 5*1024*1024 # 업로드 이지미 크기 10MB

system_instructions = ''' “당신은 중고등학교 과학 관찰 활동을 돕는 조교입니다. ”
                        “이미지에서 보이지 않는 내용이나 사람의 신원, 감정, 건강 상태 같은 “
                        “민감한 속성을 추측하지 않습니다." '''

analysis_prompt = '''
이미지를 다음 형식으로 분석해 주세요.
[관찰 사실]
- 화면에서 직접 확인되는 대상, 색상, 모양, 위치, 상태만 작성합니다.
[가능한 해석]
- 관찰 사실에 근거한 해석만 작성하고 확정적인 표현을 피합니다.
[추가 확인]
- 더 정확한 판단에 필요한 정보나 촬영 조건을 질문으로 작성합니다.

흐리거나 가려져 확인할 수 없는 내용은 ‘확인 어려움’이라고 표시해 주세요.
'''.strip()



#---------------------------------------------------
# 사용자 입력 체크
def validate_options(effort:str,detail:str) -> tuple[str,str]: # tuple:리스트 형식
    normalized_effort = effort.strip().lower() # 'low','medium','high' effort에서 공백제거하고 전부 소문자로 바꿔서 리턴하라는 뜻
    normalized_detail = detail.strip().lower() # 

    if normalized_effort not in allowed_efforts:
        raise ValueError("'low','medium','high'중에 선택해주세요.")
    if normalized_detail not in allowed_details:
        raise ValueError("'auto','low','high','original'중에 선택해주세요.")
    
    return normalized_effort, normalized_detail

# api 응답 추론토큰 사용량 체크
def extract_reasoning_token(response:object) -> int:
    usage = getattr(response,'usage',None) # api 전체 사용량
    # [기존]   output_details = getattr(response,'output_tokens_details',None)   → usage가 아니라 response에서 찾아서 항상 0
    # [OpenAI] output_details = getattr(usage,'output_tokens_details',None)
    #          return getattr(output_details,'reasoning_tokens',0) or 0
    # [Claude] 추론 토큰이 따로 없고 output_tokens에 포함됨 → 출력 토큰 전체를 반환
    return getattr(usage,'output_tokens',0) or 0 # 추론에 사용된 토크 정보

# open ai 이미지 분석 전달
def analyze_image(image_source:str,effort:str,detail:str) -> tuple[str,float,int]:
    effort,detail = validate_options(effort,detail) # 입력정보 체크 (유효성체크) 
    started_at = time.perf_counter() # 시작시간


# 모델 정보 전달 - Claude 전달
    response = client.messages.create(
        model = model,
        output_config={'effort':effort}, # 추론수준 = 얼마나 깊게 생각할지
        system = system_instructions,
        messages = [{
                'role':'user',
                'content':[
                    # [OpenAI] {'type':'input_image','image_url':image_source,'detail':detail},
                    # [Claude] data:로 시작하면 base64 블록, 아니면 url 블록
                    {'type':'image',
                    'source':{'type':'base64',
                            'media_type':image_source.split(';')[0].split(':')[1],   # 'image/png'
                            'data':image_source.split(',', 1)[1]}                   # base64 데이터
                    } if image_source.startswith('data:') else
                    {'type':'image',
                    'source':{'type':'url', 'url':image_source}},
                    {'type':'text','text':analysis_prompt},
                ],
            },],
        max_tokens = 2000,
    )


    ## 종료시간 - 시작시간
    elapesd = time.perf_counter() - started_at


    # 정상종료가 되지 않았으면 에러처리
    # [OpenAI] if response.status !='completed':
    #              details = getattr(response,'incomplete_details',None)
    #              reason = getattr(details,'reason','모름')
    # [Claude] status 대신 stop_reason으로 확인 ('end_turn' = 정상 종료)
    if response.stop_reason not in ('end_turn','stop_sequence'):
        reason = getattr(response,'stop_reason',None) or '모름'
        raise RuntimeError(f'응답이 완료되지 않았습니다.:{reason}')

    # 정상적인 결과
    # [OpenAI] result_text = response.output_text.strip()
    # [Claude] output_text 없음 → text 블록만 모아서 합침 (생각 블록 제외)
    result_text = ''.join(
        block.text for block in response.content if block.type == 'text'
    ).strip()

    # 추론에 사용된 토큰 수
    # [Claude] 추론 토큰이 따로 없어서 출력 토큰 전체 (앞에서 수정한 extract_reasoning_token 사용)
    reasoning_tokens = extract_reasoning_token(response)
    return result_text,elapesd,reasoning_tokens # 추론결과, 경과시간, 토큰수

#--------------------------------------------------------------------
# 입력된 url 체크
def validate_web_url(image_url:str)-> str:
    cleaned_url = image_url.strip() # 공백제거 # 입력할때 제거해서 넘겨도됨
    # 공백확인 공백이 하나라도 있는지 확인 캐릭터 프로그래밍 문자하나를 뜻함 문자 하나하나 중에 공백이 있는지 확인
    if any(character.isspace() for character in cleaned_url): 
        raise ValueError('URL에는 공백을 포함할 수 없습니다.')

    parsed = urlparse(cleaned_url) # urlparse : url 파싱하는 함수

    if parsed.scheme not in {'http','https'} or not parsed.netloc:
        raise ValueError('http,https로 시작하는 URL 주소를 입력하세요')
    return cleaned_url

#------------------------------------------------------------------------------------------
# 입력정보 : 로컬이미지 경로 체크
def resolve_local_path(raw_path:str) -> Path:
    cleaned_path = raw_path.strip().strip("")

    candidate = Path(cleaned_path).expanduser() # 실제 경로로 변환
    if not candidate.is_absolute(): # 절대결로인지 확인
        candidate = LAB_DIR / candidate
    return candidate.resolve() # 절대경로로 변환해서 return



#-------------------------------------------------------------------------------------------------
# 이미지 파일 형식 체크
def detect_image_mime(image_bytes):
    # 파일 확장자가 제대로 되어 있는지 확인 jpg,png,webp 3가지
    # envwith('.jpg') -> .png
    if image_bytes.startswith(b"\xff\xd8\xff"): # jpeg 파일이 \xff\xd8\xff 구성되어 있음. jpg:byte 코드 시작
        return 'image/jpeg'
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"): # png
        return 'image/png'
    if(len(image_bytes) >=12 and image_bytes.startswith(b'RIFF') and image_bytes[8:12] == b'WEBP'):
        return 'image/webp'

    raise ValueError('실제 형식이 jpg,png,webp가 아닙니다 제대로 된 이미지를 등록해주세요')

#---------------------------------------------------------------------------------------------------
# BASE64 파일변환 / open ai 로 전달할 data 변환해야힘
def to_data_url(image_path:Path) -> str:
    image_size = image_path.stat().st_size
    if image_size ==0:
        raise ValueError('빈 이미지 입니다.')
    if image_size > max_image_bytes: # 5MB
        raise ValueError('최대 이미지 크기는 5MB입니다')

    # 이미지 파일 바이너리 데이터 읽음
    image_byte = image_path.read_bytes()
    # 이미지 형식이 맞는지 확인 - jpeg,png,wbvp
    mime_type = detect_image_mime(image_byte)
    # base 64 인코딩
    encoded = base64.b64encode(image_byte).decode('ascii')
    return f'data:{mime_type};base64,{encoded}'

#----------------------------------------------------------------------------------------------------
# 프로그램 시작
def main() -> None:
    try:
        mode = input('입력방식을 선택하세요.(url/file):').strip().lower()
        effort = input('추론수준을 선택하세요.(low,medium.high, 기본 medium):').strip().lower()
        detail = input('세부수준을 선택하세요.(auto/low/high/original, 기본 high)').strip().lower()
        effort = effort or 'medium'
        detail = detail or 'high'

        # 설정값 검사 (맨 위 allowed_effort, allowed_details 사용)
        if effort not in allowed_efforts:
            raise ValueError(f'추론수준은 {allowed_efforts} 중 하나여야 합니다')
        if detail not in allowed_details:
            raise ValueError(f'세부수준은 {allowed_details} 중 하나여야 합니다')


        # 이미지 링크 입력/ url 또는 file
        if mode == 'url':
            # http,https 인지 확인 , location 포함되어 있는지 확인
            image_source = validate_web_url(input('이미지 url 입력:'))
        elif mode == 'file':
            # 상대경로이면 절대경로로 변경, jpg(클로드는 jepg),png,webp 인지 체크
            image_path = resolve_local_path(input('로컬 이미지 경로 입력:'))
            # base64 변경
            image_source = to_data_url(image_path)
        else:
            raise ValueError('입력방식은 url 또는 file 만 가능합니다')

        # 모델전달 - openai 데이터 전달 / 분석결과,경과시간,사용토큰수
        result,elapsed,reasoning_tokens = analyze_image(
            image_source=image_source,
            effort=effort,
            detail=detail,
        )
        # 출력부분
        print()
        print('[분석결과]')
        print(result)
        print('[추론수준]')
        print(effort)
        print('[이미지 세부수준]')
        print(detail)
        print('[소요시간]')
        print(f'{elapsed:.2f}초')
        print('[추론토큰]')
        print(reasoning_tokens)



    except Exception as e:
        print(f'에러코드 :{e}')









# 이미지 분석을 합니다. 파일을 업로드 하세요.
# url/file url
# url 경로를 입력하세요
# file 경로를 입력하세요.
# 이미지 품질 난이도를 선택하세요.
# 이미지 분석 난이도를 선택하세요.


# 이미지 업로드

# 분석결과