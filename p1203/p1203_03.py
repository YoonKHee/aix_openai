## 과학수업 사진을 활용한 과학축제 포스터 제작
# 1. OpenAI 사용
# 2. 이미지 파일 입력
# 3. 이미지 분석
# 4. 이미지 편집 및 포스터 생성
# 5. Base64 디코딩
# 6. 이미지 크기 및 형식 확인
# 7. outputs 폴더에 저장

import os
import time
import base64
import mimetypes
from pathlib import Path
from io import BytesIO

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError
from PIL import Image, UnidentifiedImageError


# ------------------------------------------------
# 1. 파일 및 폴더 설정
# ------------------------------------------------

LAB_DIR = Path(__file__).resolve().parent
BASE_DIR = LAB_DIR.parent

OUTPUT_DIR = LAB_DIR / 'outputs'

# 입력받은 과학수업 사진
INPUT_IMAGE_PATH = LAB_DIR / 'science_class.jpg'

# 생성된 포스터 저장 위치
OUTPUT_IMAGE_PATH = OUTPUT_DIR / 'science_poster.png'


# ------------------------------------------------
# 2. 환경변수 및 OpenAI 설정
# ------------------------------------------------

load_dotenv(BASE_DIR / '.env')

api_key = os.getenv('open_ai_key')

if not api_key:
    raise ValueError('OpenAI API 키를 확인하세요.')

client = OpenAI(api_key=api_key)


# ------------------------------------------------
# 3. 모델 및 이미지 속성
# ------------------------------------------------

analysis_model = 'gpt-5.6'
image_model = 'gpt-image-2'

image_size = '1536x1024'
image_quality = 'medium'

EXPECTED_SIZE = (1536, 1024)


# ------------------------------------------------
# 4. 이미지 분석 프롬프트
# ------------------------------------------------

analysis_prompt = '''
당신은 중학교 과학수업을 분석하는 교육 전문가입니다.

입력된 과학수업 사진을 분석하여 포스터 제작에 활용할
핵심 내용을 추출해주세요.

다음 형식으로 작성하세요.

[사진 속 관찰 내용]
- 사진에 실제로 보이는 실험 도구와 재료
- 학생들의 과학 활동 모습
- 실험 및 관찰 장면

[과학 활동 주제]
- 사진에서 확인할 수 있는 과학 활동 주제
- 관련 과학 분야

[포스터 활용 요소]
- 포스터에서 강조할 수 있는 시각적 요소
- 사진에서 유지해야 할 주요 장면

주의사항:
- 사진에 보이지 않는 내용을 추측하지 마세요.
- 확인할 수 없는 실험 결과를 만들어내지 마세요.
- 사람의 신원이나 개인정보를 추측하지 마세요.
'''


# ------------------------------------------------
# 5. 포스터 제작 프롬프트
# ------------------------------------------------

poster_prompt = '''
입력된 과학수업 사진을 활용하여
중학교 봄 과학축제 홍보 포스터를 제작해주세요.

[디자인 방향]

1. 입력된 과학수업 사진을 포스터의 핵심 이미지로 활용합니다.
2. 사진에 있는 실제 과학 실험 장면과 도구를 최대한 유지합니다.
3. 과학수업 사진과 어울리는 밝고 세련된 디자인을 적용합니다.
4. 파란색, 하늘색, 연두색을 주요 색상으로 사용합니다.
5. 망원경, 행성, 현미경, 원자 모형 등의 과학 그래픽을
   자연스럽게 배치합니다.
6. 깔끔한 평면 벡터 디자인과 부드러운 3차원 질감을 결합합니다.

[레이아웃]

- 가로형 1536x1024 포스터
- 위쪽에는 제목을 넣을 수 있는 넓은 여백
- 중앙에는 과학수업 사진을 강조
- 오른쪽 아래에는 추가 문구를 넣을 수 있는 여백
- 전체적으로 밝고 창의적인 학교 축제 분위기

[학생 사진 관련 주의사항]

- 학생의 실제 모습과 활동 장면을 존중합니다.
- 얼굴을 임의로 생성하거나 다른 사람으로 변경하지 않습니다.
- 식별 가능한 학생 얼굴은 자연스럽게 비식별 처리합니다.

[금지 사항]

- 임의의 학교명이나 학교 로고 생성 금지
- 잘못된 한글 및 의미 없는 글자 생성 금지
- 워터마크 생성 금지
- 실제 사진에 없는 실험 결과를 만들어내지 마세요.

포스터에 글자를 넣지 말고
나중에 제목과 행사 정보를 추가할 수 있도록 제작하세요.
'''


# ------------------------------------------------
# 6. 입력 이미지 확인
# ------------------------------------------------

def check_input_image(image_path: Path) -> str:

    if not image_path.exists():
        raise FileNotFoundError(
            f'입력 이미지가 없습니다: {image_path}'
        )

    # 이미지 MIME 타입 확인
    mime_type, _ = mimetypes.guess_type(image_path)

    if mime_type not in (
        'image/png',
        'image/jpeg',
        'image/webp'
    ):
        raise ValueError('PNG, JPG, WEBP 이미지만 가능합니다.')

    # Pillow를 이용한 이미지 확인
    try:
        with Image.open(image_path) as image:
            image.verify()

    except (UnidentifiedImageError, OSError) as e:
        raise ValueError(f'이미지 파일을 확인할 수 없습니다: {e}')

    print(f'입력 이미지: {image_path}')
    print(f'이미지 형식: {mime_type}')

    return mime_type


# ------------------------------------------------
# 7. 이미지 분석
# ------------------------------------------------

def analyze_image(image_path: Path, mime_type: str) -> str:

    started_at = time.perf_counter()

    # 이미지 파일을 Base64로 변환
    image_base64 = base64.b64encode(
        image_path.read_bytes()
    ).decode('utf-8')

    # 이미지 분석 요청
    response = client.responses.create(
        model=analysis_model,
        input=[
            {
                'role': 'user',
                'content': [
                    {
                        'type': 'input_text',
                        'text': analysis_prompt
                    },
                    {
                        'type': 'input_image',
                        'image_url': (
                            f'data:{mime_type};base64,{image_base64}'
                        )
                    }
                ]
            }
        ]
    )

    analysis_result = response.output_text

    if not analysis_result:
        raise ValueError('이미지 분석 결과가 없습니다.')

    elapsed = time.perf_counter() - started_at

    print('\n========== 이미지 분석 결과 ==========')
    print(analysis_result)
    print(f'\n분석 소요시간: {elapsed:.2f}초')

    return analysis_result


# ------------------------------------------------
# 8. 이미지 생성 결과 확인 및 Base64 디코딩
# ------------------------------------------------

def decode_png(
    image_base64: str | None,
    expected_size: tuple[int, int]
) -> bytes:

    if not image_base64:
        raise ValueError('생성된 이미지 데이터가 없습니다.')

    try:
        # Base64 문자열을 이미지 바이트로 변환
        image_bytes = base64.b64decode(
            image_base64,
            validate=True
        )

    except (ValueError, base64.binascii.Error) as e:
        raise ValueError(f'Base64 변환 오류: {e}')

    # 이미지 형식과 크기 확인
    try:
        with Image.open(BytesIO(image_bytes)) as image:

            image.load()

            if image.format != 'PNG':
                raise ValueError('PNG 형식이 아닙니다.')

            if image.size != expected_size:
                raise ValueError(
                    f'이미지 크기 오류: {image.size}'
                )

    except (UnidentifiedImageError, OSError) as e:
        raise ValueError(f'이미지 파일 확인 오류: {e}')

    return image_bytes


# ------------------------------------------------
# 9. 과학수업 사진을 활용한 포스터 생성
# ------------------------------------------------

def generate_poster(
    image_path: Path,
    analysis_result: str
) -> Path:

    started_at = time.perf_counter()

    # 분석 결과를 포스터 제작 프롬프트에 추가
    final_prompt = f'''
    {poster_prompt}

    [입력 사진 분석 결과]

    {analysis_result}

    위 분석 결과를 참고하되,
    실제 입력 사진을 포스터의 핵심 이미지로 활용하세요.
    '''

    # 원본 사진을 이용한 이미지 편집 요청
    with open(image_path, 'rb') as image_file:

        result = client.images.edit(
            model=image_model,
            image=image_file,
            prompt=final_prompt,
            size=image_size,
            quality=image_quality,
            output_format='png'
        )

    # 반환된 이미지 데이터 추출
    image_item = result.data[0] if result.data else None

    image_base64 = getattr(
        image_item,
        'b64_json',
        None
    )

    # Base64 디코딩 및 이미지 검증
    image_bytes = decode_png(
        image_base64,
        EXPECTED_SIZE
    )

    # 출력 폴더 생성
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # 이미지 파일 저장
    OUTPUT_IMAGE_PATH.write_bytes(image_bytes)

    elapsed = time.perf_counter() - started_at

    print('\n========== 포스터 생성 완료 ==========')
    print(f'생성 파일: {OUTPUT_IMAGE_PATH.resolve()}')
    print(f'이미지 크기: {image_size}')
    print(f'생성 품질: {image_quality}')
    print(f'소요시간: {elapsed:.2f}초')

    return OUTPUT_IMAGE_PATH


# ------------------------------------------------
# 10. 메인 실행 함수
# ------------------------------------------------

def main() -> None:

    try:

        total_started_at = time.perf_counter()

        # 1. 입력 이미지 확인
        mime_type = check_input_image(
            INPUT_IMAGE_PATH
        )

        # 2. 이미지 분석
        analysis_result = analyze_image(
            INPUT_IMAGE_PATH,
            mime_type
        )

        # 3. 포스터 생성
        result_path = generate_poster(
            INPUT_IMAGE_PATH,
            analysis_result
        )

        total_elapsed = time.perf_counter() - total_started_at

        print('\n========== 전체 작업 완료 ==========')
        print(f'최종 파일: {result_path}')
        print(f'전체 소요시간: {total_elapsed:.2f}초')

    except OpenAIError as e:
        print(f'OpenAI API 오류: {e}')

    except Exception as e:
        print(f'프로그램 오류: {e}')


# ------------------------------------------------
# 11. 프로그램 실행
# ------------------------------------------------

if __name__ == '__main__':
    main()