# 경주에 대한 여행 포스터를 생성하시오
# 파일 이름은 직접입력 input으로 넣어서
# 사이즈도 직접입력


import os
import time
from pathlib import Path
from dotenv import load_dotenv
import sys
from anthropic import Anthropic
import anthropic
#--------------------------------------------------------------
import base64
import binascii
from io import BytesIO
from PIL import Image,UnidentifiedImageError
from playwright.sync_api import sync_playwright
#--------------------------------------------------------------------------------------------------------------------------
# 1. 파일 불러오기
load_dotenv()
api_key = os.getenv('anthropic_api_key')
# print(api_key)
#--------------------------------------------------------------
# 파일위치 확인
OUTPUT_DIR = Path(__file__).resolve().parent/'outputs'
print(OUTPUT_DIR)
#--------------------------------------------------------------------------------------------------------------------------
# 2. client 연결
client = Anthropic(api_key=api_key)
#-------------------------------------------------------------------------------------------------------------------------
# 3. 모델속성 설정
model = 'claude-haiku-5-5'
image_size = input('ex: 1536,1024>>').strip()

# [기존] EXPECTED_SIZE = input('(1536,1024)>>')   → 두 번 입력, 문자열이라 튜플 아님
# 입력 한 번으로 튜플 만들기
size_parts = image_size.split(',')                         # '1536,1024' → ['1536', '1024']
if len(size_parts) != 2 or not size_parts[0].strip().isdigit() or not size_parts[1].strip().isdigit():
    raise ValueError('크기는 1536,1024 형식으로 입력하세요')

EXPECTED_SIZE = (int(size_parts[0]), int(size_parts[1]))   # 생성된 이미지 사이즈 확인 (1536, 1024)
image_quality = 'medium'
base_image_path = (OUTPUT_DIR/input('저장할 파일 이름 ex: gyeongju.png>>').strip()).with_suffix('.png')
# [기존] reference_image = input('이미지url을 넣으세요')
# 참고 이미지 파일 경로 입력 → base64로 변환 (이미지 분석 수업의 to_data_url과 같은 원리)
reference_path = Path(input('참고 이미지 파일 경로>>').strip().strip('"')).expanduser()
if not reference_path.is_file():
    raise FileNotFoundError(f'파일이 없습니다: {reference_path}')
if reference_path.stat().st_size > 5*1024*1024:
    raise ValueError('참고 이미지는 5MB 이하만 가능합니다')

media_types = {'.jpg':'image/jpeg', '.jpeg':'image/jpeg', '.png':'image/png', '.webp':'image/webp'}
reference_media_type = media_types.get(reference_path.suffix.lower())
if reference_media_type is None:
    raise ValueError('참고 이미지는 jpg, png, webp만 가능합니다')
reference_data = base64.b64encode(reference_path.read_bytes()).decode('ascii')

# [기존] 프롬프트에 url을 넣고 "들어가서 참고" → Claude는 접속 못 함
poster_prompt = '''
첨부한 이미지를 참고해서 경주를 소개하는 여행 포스터 배경 일러스트를 만든다.
이미지 속 건축물, 풍경, 색감의 분위기를 살려서 단순한 벡터 그림으로 표현한다.
위쪽에는 나중에 제목을 넣을 넓고 깨끗한 여백을 남긴다.
글자, 숫자, 워터마크, 사람 얼굴은 넣지 않는다.
'''.strip()
svg_instructions = f'''당신은 SVG 코드로 일러스트를 그리는 벡터 디자이너입니다.
요청받은 그림을 하나의 완성된 SVG 코드로만 출력하고, 설명이나 ``` 는 쓰지 않습니다.
SVG는 width="{EXPECTED_SIZE[0]}" height="{EXPECTED_SIZE[1]}" viewBox="0 0 {EXPECTED_SIZE[0]} {EXPECTED_SIZE[1]}" 로 만듭니다.
<text> 태그와 외부 이미지(<image>)는 사용하지 않습니다.
부드러운 3차원 질감은 그라데이션과 그림자로 표현합니다.'''
#--------------------------------------------------------------------------------------------------------------------------
def svg_to_png(svg_code:str|None,expected_size:tuple[int,int])-> bytes:
    if not svg_code:
        raise ValueError('이미지가 없습니다.')
    width, height = expected_size
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width':width,'height':height})
        page.set_content(f'<html><body style="margin:0">{svg_code}</body></html>')
        image_bytes = page.screenshot()          # path 없이 → png 바이트 반환
        browser.close()
    # 이미지확인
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
#--------------------------------------------------------------
# 이미지 생성모델 전달 / 저장위치 전달
def generate_poster() -> Path:
    started_at = time.perf_counter() # 시작시간

    result = client.messages.create(
            model = model,
            max_tokens = 16000,
            output_config = {'effort':image_quality},
            system = svg_instructions,
            # [기존] messages = [{'role':'user','content':poster_prompt}]
            # 참고 이미지 + 프롬프트 같이 보내기 (이미지 먼저, 글은 뒤에)
            messages = [{
                'role':'user',
                'content':[
                    {'type':'image',
                    'source':{'type':'base64', 'media_type':reference_media_type, 'data':reference_data}},
                    {'type':'text','text':poster_prompt},
                ],
            }],
        )
    if result.stop_reason not in ('end_turn','stop_sequence'):
            raise RuntimeError(f'응답이 완료되지 않았습니다.:{result.stop_reason}')
    text = ''.join(block.text for block in result.content if block.type == 'text')
    start = text.find('<svg')
    end = text.rfind('</svg>')
    svg_code = text[start:end + len('</svg>')] if start != -1 and end != -1 else None
    image_bytes = svg_to_png(svg_code,EXPECTED_SIZE)
    # 폴더에 이미지 저장
    OUTPUT_DIR.mkdir(parents=True,exist_ok=True)
    base_image_path.write_bytes(image_bytes) # 파일저장(OUTPUT_DIR/'image_science.png')
    # [Claude] 추가: 원본 SVG도 저장 (image_science.svg) - 나중에 코드로 수정 가능
    base_image_path.with_suffix('.svg').write_text(svg_code, encoding='utf-8')
    finished_at = time.perf_counter() - started_at
    output_tokens = result.usage.output_tokens
    print(f'생성파일:{base_image_path.resolve()}') # resolve 절대위치값
    print(f'이미지크기 :{image_size}')
    print(f'생성품질 :{image_quality}')
    print(f'소요시간 :{finished_at:.2f}초')
    print(f'소요토큰 :{output_tokens}')
    
    
    return base_image_path # 이미지 저장 위치 리턴 Path
#-----------------------------------------------------------
# 실행
def main() -> None:
    try:
        generate_poster() # 프로그램실행
    except Exception as e:
        print(f'에러코드:{e}')

# 해당파일에서 바로 실행을 하면 main() 함수를 실행
if __name__ =='__main__':
    main()