"""
나홀로 요리 추천 사이트 - Django 설정 파일 (config/settings.py)

★ 자주 고치는 곳
  - OpenAI 키 : 프로젝트 폴더(manage.py 있는 곳)에 .env 파일을 만들고 OPENAI_API_KEY=sk-... 한 줄 적기
                키가 없으면 냉장고 사진 분석이 '데모 모드'로 동작해요 (예시 재료를 보여 줌)
  - 앱 추가   : INSTALLED_APPS
"""
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

# [추가] .env 파일 읽기 (python-dotenv 를 설치하지 않아도 동작하도록 직접 읽음)
_env = BASE_DIR / '.env'
if _env.exists():
    for _line in _env.read_text(encoding='utf-8').splitlines():
        if '=' in _line and not _line.strip().startswith('#'):
            _k, _v = _line.split('=', 1)
            os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', '')          # 냉장고 사진 분석용 (없으면 데모 모드)
OPENAI_MODEL = os.environ.get('OPENAI_MODEL', 'gpt-4o-mini')   # 이미지를 볼 수 있는 모델
FOODSAFETY_API_KEY = os.environ.get('FOODSAFETY_API_KEY', '')  # [추가] 식품안전나라 인증키 (레시피 가져오기 : python manage.py load_recipes)

SECRET_KEY = "django-insecure-xsg=mv1-^--g=me43_lij#8()+-_3v&)$mm2njkpx#da*$-60u"
DEBUG = True
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',   # 가격에 콤마 찍기 ({{ 가격|intcomma }})
    'cook',                      # [추가] 나홀로 요리 추천 앱
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,   # cook/templates 폴더를 자동으로 찾음
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'cook.context_processors.cart_count',   # [추가] 모든 페이지 헤더에 장바구니 개수 표시
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = 'ko-kr'
TIME_ZONE = 'Asia/Seoul'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']   # [추가] static/css · static/js

# [추가] 업로드한 냉장고 사진 저장 위치 (media/uploads/)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024   # 사진 10MB 까지

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
