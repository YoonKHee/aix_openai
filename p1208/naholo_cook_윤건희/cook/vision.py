"""
냉장고 사진 분석 (cook/vision.py)

  analyze_fridge(사진 바이트, 파일 형식) → (['양파', '당근', ...], 'ai' 또는 'demo', 안내 문구)

  1) settings.OPENAI_API_KEY 가 있으면 : OpenAI 이미지 분석(Chat Completions + 이미지)으로 재료 이름을 받아요
  2) 키가 없거나 호출이 실패하면     : '데모 모드' — 사진 내용과 상관없이 예시 재료를 돌려줘요
                                       (같은 사진이면 항상 같은 결과가 나오도록 파일 내용으로 고름)

  ※ 외부 라이브러리(openai, requests) 없이 파이썬 기본 urllib 만 사용 → 설치할 것 없음
"""
import base64
import hashlib
import json
import random
import urllib.error
import urllib.request

from django.conf import settings

from .seed_data import INGREDIENT_WORDS

# 데모 모드에서 고를 '냉장고에 있을 법한' 재료
DEMO_POOL = ['양파', '대파', '감자', '당근', '애호박', '양배추', '시금치', '브로콜리',
            '파프리카', '오이', '토마토', '버섯', '두부', '계란', '마늘', '배추']

# [수정] 야채칸만 → 냉장고 안 식재료 전체 (칸 · 문 선반 · 반찬통 · 포장 식품까지)
#        정해진 32개 목록으로만 답하게 하던 것을 풀고, 보이는 식재료를 한국어 기본 이름으로 받음
PROMPT = (
    '이 사진은 냉장고 안을 찍은 사진입니다. 칸 · 문 선반 · 서랍 · 반찬통 · 포장 식품까지 보고, '
    '요리에 쓸 수 있는 식재료를 모두 골라 주세요. '
    '이름은 한국어 기본 이름으로 짧게 써 주세요 (예: 달걀 → 계란, 삼겹살 → 돼지고기, 방울토마토 → 토마토). '
    f'다음 이름과 같은 재료면 이 이름을 그대로 쓰세요: {", ".join(INGREDIENT_WORDS)}. '
    '소금 · 간장 · 케첩 같은 양념, 음료 · 술 · 과자는 빼고, 확실히 보이는 것만 고르세요. '
    '답은 JSON 한 줄로만: {"ingredients": ["양파", "당근"]}'
)


def _demo(data):
    """파일 내용으로 시드를 만들어서, 같은 사진이면 항상 같은 재료 5개를 고름"""
    seed = int(hashlib.md5(data).hexdigest(), 16)
    rnd = random.Random(seed)
    return rnd.sample(DEMO_POOL, 5)


def _call_openai(data, content_type):
    b64 = base64.b64encode(data).decode()
    body = {
        'model': settings.OPENAI_MODEL,
        'messages': [{
            'role': 'user',
            'content': [
                {'type': 'text', 'text': PROMPT},
                {'type': 'image_url', 'image_url': {'url': f'data:{content_type};base64,{b64}'}},
            ],
        }],
        'response_format': {'type': 'json_object'},
        'max_completion_tokens': 500,   # [수정] 냉장고 전체라 재료가 많아서 300 → 500 / 새 모델은 max_tokens 대신 이 이름을 씀 (gpt-4o-mini 도 지원)
    }
    req = urllib.request.Request(
        'https://api.openai.com/v1/chat/completions',
        data=json.dumps(body).encode(),
        headers={'Authorization': f'Bearer {settings.OPENAI_API_KEY}', 'Content-Type': 'application/json'},
    )
    with urllib.request.urlopen(req, timeout=40) as res:   # requests.post(...) 와 같은 역할
        answer = json.loads(res.read())['choices'][0]['message']['content']
    names = json.loads(answer).get('ingredients', [])
    # '달걀' → '계란' 처럼 같은 재료의 다른 이름을 맞추고(recipe_api.canon), 양념은 빼고, 중복 제거
    # [수정] 32개 목록 밖의 재료(연어, 숙주 등)도 남김 → 공공데이터 레시피 1,000여 개의 재료와 비교됨
    from .recipe_api import canon, SEASONINGS
    return [n for n in dict.fromkeys(canon(str(x).strip()) for x in names) if n and n not in SEASONINGS][:20]


def error_text(e):
    """OpenAI 오류를 사람이 읽을 수 있게 : 'HTTP 401 · Incorrect API key provided ...'"""
    if isinstance(e, urllib.error.HTTPError):
        try:
            msg = json.loads(e.read().decode('utf-8')).get('error', {}).get('message', '')
        except Exception:
            msg = ''
        hint = {401: '키가 틀렸거나 만료됨', 403: '이 키로 쓸 수 없는 모델', 404: '모델 이름 확인 (.env 의 OPENAI_MODEL)',
                429: '사용 한도 · 크레딧 부족 또는 요청이 너무 많음'}.get(e.code, '')
        return f'HTTP {e.code} {hint} · {msg[:120]}'.strip(' ·')
    return f'{e.__class__.__name__} {e}'[:150]


def analyze_fridge(data, content_type='image/jpeg'):
    """data : 사진 파일 내용(bytes). 파일 객체 대신 바이트를 받아서, 분석 중에 원본 파일이 비는 일이 없게 함"""
    if settings.OPENAI_API_KEY:
        try:
            found = _call_openai(data, content_type or 'image/jpeg')
            if found:
                return found, 'ai', '사진에서 재료를 찾았습니다. 잘못 인식된 재료는 눌러서 빼 주세요.'
            return _demo(data), 'demo', '사진에서 재료를 찾지 못해 예시 재료를 표시했습니다. 아래에서 수정해 주세요.'
        except Exception as e:   # 키 오류 · 크레딧 부족 · 인터넷 문제 등
            return _demo(data), 'demo', f'이미지 분석에 실패해 예시 재료를 표시했습니다. ({error_text(e)})'
    return _demo(data), 'demo', '데모 모드: API 키가 없어 예시 재료를 표시했습니다. 아래에서 수정해 주세요.'
