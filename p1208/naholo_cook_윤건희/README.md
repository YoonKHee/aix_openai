# 나홀로쿡 — 나홀로 요리 추천 사이트 (Django)

냉장고 야채칸 사진을 올리면 재료를 인식하고, 지금 만들 수 있는 **추천 요리 2가지**를 알려 주는 사이트입니다.
부족한 재료는 바로 장바구니에 담아 **식재료 · 밀키트 배달**을 요청할 수 있어요.
대상 : 혼자 사는 직장인 · 신혼부부

## 실행 방법 (Windows 명령 프롬프트 기준)

```
cd naholo_cook
pip install -r requirements.txt
python manage.py migrate        ← 표 만들기 + 예시 데이터(레시피 20개 · 상품 25개 · 후기 7개) 자동 입력
python manage.py runserver
```
브라우저에서 http://127.0.0.1:8000 접속

관리자 페이지를 쓰려면 `python manage.py createsuperuser` 로 계정을 만든 뒤 http://127.0.0.1:8000/admin/

## 요리 · 상품 사진 넣기 (추천)

사진이 없으면 이름만 적힌 기본 썸네일이 나와요. 사진을 넣으면 실제 쇼핑몰처럼 보입니다.
1. `python manage.py createsuperuser` 로 관리자 계정 만들기
2. http://127.0.0.1:8000/admin/ → 레시피 또는 상품 → 하나 열기 → **요리 사진 / 상품 사진** 에 파일 올리고 저장
3. 사진은 `media/recipes/` · `media/products/` 에 저장돼요 (직접 찍은 사진이나 무료 이미지 사이트 사진 사용)

## 공공데이터 레시피 가져오기 (식약처 조리식품 레시피 DB)

1. 식품안전나라(www.foodsafetykorea.go.kr) 회원가입 → 상단 **공공데이터 활용 → 데이터셋 → 오픈API** 에서 「조리식품의 레시피 DB」 인증키 신청
2. manage.py 옆 `.env` 파일에 `FOODSAFETY_API_KEY=발급받은키` 한 줄 추가
3. 실행
```
python manage.py migrate          ← 처음 한 번 (원본 번호 · 사진 주소 칸 추가)
python manage.py load_recipes     ← 1~1000번 레시피 가져오기
```
- 인증키 없이 동작만 확인 : `python manage.py load_recipes --sample`
- 범위 지정 : `python manage.py load_recipes --start 1001 --end 1200`
- 다시 실행해도 같은 레시피는 새로 만들지 않고 내용만 갱신돼요
- 재료 이름은 냉장고 인식 단어(양파 · 두부 · 계란 …)로 맞춰 저장해서 사진 · 재료 추천에 바로 쓰여요 (규칙: `cook/recipe_api.py`)
- 조리 시간은 API 에 없어서 단계 수로 어림한 값이에요 (단계당 5분)

## 냉장고 사진 AI 분석 켜기 (선택)

1. `.env.example` 을 복사해서 이름을 `.env` 로 바꾸기 (manage.py 와 같은 폴더)
2. `OPENAI_API_KEY=sk-...` 에 키 넣기 → 서버 다시 실행
3. 키가 없으면 **데모 모드** : 사진과 상관없이 예시 재료 5개를 보여 주고, 화면에서 재료를 고쳐 추천받을 수 있어요

## 메뉴 구조

| 주소 | 화면 | 내용 |
|---|---|---|
| `/` | 메인페이지 | 사진 업로드 · 재료 검색, 이용 방법, 요리 추천, 식재료, 밀키트, 맞춤 큐레이션, 사용후기 |
| `/recommend/` | 요리추천 | 사진 업로드 → 재료 인식 → 재료 칩 수정 → 추천 요리 2가지 → 부족 재료 담기 · 밀키트 |
| `/recipes/` | 레시피 | 검색 · 종류 · 정렬, 상세(1인분/2인분 자동 환산, 재료 바로 담기) |
| `/shop/` · `/mealkit/` | 식재료 · 밀키트 | 상품 목록 · 정렬 · 담기 |
| `/reviews/` | 사용후기 | 가구 유형 필터, 별점 후기 작성 |
| `/cart/` · `/order/` | 장바구니 · 주문 | 수량 변경, 배송비(3만 원 이상 무료), 배달 요청(결제는 시연용) |
| `/about/` | 서비스 소개 | 제안 목적 · 핵심 기능 · 메뉴 구조도 · 스토리보드 · 테스트 항목 |

## 파일 구성

```
naholo_cook/
├─ config/settings.py      설정 (.env 읽기, media 폴더)
├─ cook/
│  ├─ models.py            레시피 · 상품 · 후기 · 주문 · 냉장고 사진
│  ├─ views.py             페이지별 처리 + 추천 계산(recommend_recipes)
│  ├─ vision.py            냉장고 사진 분석 (OpenAI / 데모 모드)
│  ├─ recipe_api.py        식약처 레시피 API 호출 · 재료 정리
│  ├─ management/commands/load_recipes.py   레시피 가져오기 명령
│  ├─ seed_data.py         예시 데이터 (레시피 · 상품 · 후기 · 인식할 재료 이름)
│  ├─ urls.py              주소 목록 = 메뉴 구조도
│  └─ templates/cook/      화면 html
└─ static/css/style.css · static/js/main.js
```

## 추천 방식
레시피의 **주재료** 중 가진 재료가 몇 % 인지(일치율) 계산해서 높은 순으로 2개를 보여 줘요.
일치율이 같으면 겹치는 재료가 많은 순 → 조리 시간이 짧은 순. 소금 · 간장 같은 양념은 집에 있다고 보고 계산에서 뺍니다.

## 데이터
처음에는 예시 레시피 20개 · 상품 25개가 들어 있어요. `load_recipes` 로 식약처 공공데이터 레시피를 더할 수 있습니다.
