# open ai 사용
# stream
# 멀티턴
# pydantic,모더레이션
# 이미지 분석
# 이미지 생성 - 수정,추가
# 음성파일 확인


# 이미지 생성
import os
import time
from pathlib import Path
from dotenv import load_dotenv
import sys
from anthropic import Anthropic,AnthropicError
import anthropic

# 이미지 생성관련-------------------------------------------------------------------------------------------------
import base64
import binascii # 아스키 코드로 바꾸는것 ([OpenAI] b64decode 실패 에러 binascii.Error 확인용)
from io import BytesIO # 메모리에서 이미지를 체크할 수 있는 라이브러리/파일 다운로드
from PIL import Image,UnidentifiedImageError # 이미지 열기. 크기 체크 / 인식오류
# [Claude] 추가: SVG를 브라우저로 열어서 png로 캡처 (pip install playwright → playwright install chromium)
from playwright.sync_api import sync_playwright

# 1. 파일불러오기
load_dotenv()
api_key = os.getenv('anthropic_api_key')
# print(api_key)                                   # [기존] 키 출력 → 주석 처리
#---------------------------------------------------------------------------------------------------------------
# 파일저장 위치확인
LAB_DIR =  Path(__file__).resolve().parent # 파일위치
BASE_DIR = Path(__file__).resolve().parent.parent # 부모폴더 위치  ([기존] BASE_DIT 오타)
OUTPUT_DIR = Path(__file__).resolve().parent/'outputs' # 파일이 있는 폴더 안의 outputs 폴더에 저장
print(OUTPUT_DIR)#  파일위치확인
#---------------------------------------------------------------------------------------------------------------
# 2. client 연결
client = Anthropic(api_key=api_key)
#---------------------------------------------------------------------------------------------------------------
# 3. 모델 속성값 설정
# [OpenAI] model = 'gpt-image-2'
# [Claude] 이미지 생성 모델 없음 → SVG 코드를 글로 생성
model = 'claude-haiku-5-5'

# [OpenAI] API 옵션
# [Claude] 옵션 없음 → 인스트럭션에 크기를 적음
image_size = '1536x1024'                            # [기존] '1536*1024' → x 로 수정
EXPECTED_SIZE = (1536,1024) # 생성된 이미지 사이즈 확인
# [OpenAI] low/medium/high 이미지 품질
# [Claude] 옵션 없음 → effort로 대신
image_quality = 'medium' # 이미지 생성 품질

# [OpenAI] .png로 저장
# [Claude] SVG를 png로 변환해서 저장 + 원본 .svg도 같이 저장
base_image_path = OUTPUT_DIR/'image_science.png' # 이미지 저장 경로 및 파일이름
poster_prompt ='''
중학교 봄 과학 축제 포스터에 사용할 글자가 없는 가로형 배경 일러스트.
밝은 아이보리 배경, 파란 격자무늬 모서리, 망원경, 행성 모형,
현미경, 새싹이 자라는 친환경 실험 장치가 조화롭게 배치되어 있다.
깔끔한 평면 벡터와 부드러운 3차원 질감을 결합하고,
위쪽에는 나중에 제목을 넣을 넓고 깨끗한 여백을 남긴다.
오른쪽 아래에는 나중에 새 요소를 추가할 수 있도록 단순한 빈 공간을 남긴다.
글자, 숫자, 학교 로고, 워터마크, 사람 얼굴은 넣지 않는다.
'''.strip()

# [Claude] 추가: SVG로 그리라는 인스트럭션 (size 옵션 대신 크기를 여기에 적음)
svg_instructions = f'''당신은 SVG 코드로 일러스트를 그리는 벡터 디자이너입니다.
요청받은 그림을 하나의 완성된 SVG 코드로만 출력하고, 설명이나 ``` 는 쓰지 않습니다.
SVG는 width="{EXPECTED_SIZE[0]}" height="{EXPECTED_SIZE[1]}" viewBox="0 0 {EXPECTED_SIZE[0]} {EXPECTED_SIZE[1]}" 로 만듭니다.
<text> 태그와 외부 이미지(<image>)는 사용하지 않습니다.
부드러운 3차원 질감은 그라데이션과 그림자로 표현합니다.'''
#---------------------------------------------------------------------------------------------------------------
# [OpenAI] decode_png() : 이미지가 base64 코드로 넘어옴 → png 바이트로 변환 → 검사
# [Claude] svg_to_png() : SVG 코드로 넘어옴 → 브라우저로 캡처해서 png 바이트 → 검사 (검사 부분은 같음)
def svg_to_png(svg_code:str|None,expected_size:tuple[int,int])-> bytes:
    if not svg_code:
        raise ValueError('이미지가 없습니다.')
    # 이미지 변환
    # [OpenAI] image_bytes = base64.b64decode(image_base64,validate=True)
    # [Claude] SVG를 브라우저 화면(expected_size 크기)에 띄우고 캡처
    width, height = expected_size
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width':width,'height':height})
        page.set_content(f'<html><body style="margin:0">{svg_code}</body></html>')
        image_bytes = page.screenshot()          # path 없이 → png 바이트 반환
        browser.close()

    # 이미지 확인
    # [기존] try/except로 감싸서 에러를 출력만 하고 넘어감 → 검사가 소용없음
    #        → try 없이 raise 해서 main()의 except에서 출력
    try:
        with Image.open(BytesIO(image_bytes)) as image:
            image.load()
            if image.format != 'PNG':
                raise ValueError('반환된 이미지가 PNG 형식이 아닙니다.')
            if image.size != expected_size:
                raise ValueError(f'이미지 크기 다름:{image.size} (기대값 {expected_size})')
    except UnidentifiedImageError:
        raise ValueError('이미지를 인식할 수 없습니다.')

    return image_bytes
#---------------------------------------------------------------------------------------------------------------
# 이미지를 생성해달라고 모델 전달 / 이미지를 저장한 위치 전달
def generate_poster() -> Path:
    started_at = time.perf_counter() # 시작시간

    # [OpenAI] result = client.images.generate(model=model, prompt=poster_prompt,
    #                                          size=image_size, quality=image_quality,
    #                                          output_format='png')
    # [Claude] 이미지 생성 API 없음 → messages.create로 SVG 코드 요청
    result = client.messages.create(
        model = model,
        max_tokens = 16000,                       # SVG 코드가 길어서 넉넉하게
        output_config = {'effort':image_quality}, # quality 대신 effort (오류 나면 이 줄 삭제)
        system = svg_instructions,                # 크기는 인스트럭션에
        messages = [{'role':'user','content':poster_prompt}],
    )

    # [Claude] 추가: 정상종료 확인 (SVG가 길어서 max_tokens에 걸리면 중간에 잘림)
    if result.stop_reason not in ('end_turn','stop_sequence'):
        raise RuntimeError(f'응답이 완료되지 않았습니다.:{result.stop_reason}')

    # [OpenAI] image_item = result.data[0] if result.data else None
    #          image_base64 = getattr(image_item,'b64_json',None)
    # [Claude] text 블록에서 <svg ~ </svg> 부분만 꺼내기
    text = ''.join(block.text for block in result.content if block.type == 'text')
    start = text.find('<svg')
    end = text.rfind('</svg>')
    svg_code = text[start:end + len('</svg>')] if start != -1 and end != -1 else None

    # [OpenAI] image_bytes = decode_png(image_base64,EXPECTED_SIZE)
    image_bytes = svg_to_png(svg_code,EXPECTED_SIZE)

    # 파일저장
    # 폴더생성 - 상위폴더가 없으면 그 폴더 생성후 그 안에 폴더 생성
    # mkdir : 폴더생성 make dir, exist_ok: 폴더생성하는데 그 폴더가 존재면 에러내지말고 그냥 넘어가.
    OUTPUT_DIR.mkdir(parents=True,exist_ok=True)
    base_image_path.write_bytes(image_bytes) # 파일저장(OUTPUT_DIR/'image_science.png')
    # [Claude] 추가: 원본 SVG도 저장 (image_science.svg) - 나중에 코드로 수정 가능
    base_image_path.with_suffix('.svg').write_text(svg_code, encoding='utf-8')
    finished_at = time.perf_counter() - started_at

    print(f'생성파일:{base_image_path.resolve()}') # resolve 절대위치값
    print(f'이미지크기 :{image_size}')
    print(f'생성품질 :{image_quality}')
    print(f'소요시간 :{finished_at:.2f}초')
    return base_image_path # 이미지 저장 위치 리턴 Path
#---------------------------------------------------------------------------------------------------------------
# 실행
def main() -> None:
    try:
        generate_poster() # 프로그램실행
    except Exception as e:
        print(f'에러코드:{e}')

# 해당파일에서 바로 실행을 하면 main() 함수를 실행
if __name__ =='__main__':
    main()