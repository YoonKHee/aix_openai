from django.shortcuts import render, redirect, get_object_or_404
from .forms import FridgePhotoForm
from .models import FridgePhoto, Ingredient
from mypage.models import FridgeItem
from pathlib import Path
import os
import base64
import json
import mimetypes
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel
from .models import FridgePhoto, Ingredient, Recipe

# 1 파일 불러오기
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
# print('찾는 위치:', BASE_DIR / '.env')
# print('파일 있음:', (BASE_DIR / '.env').exists())
load_dotenv(BASE_DIR/'.env')
api_key = os.getenv('open_api_key')
# print('키:', api_key)

# 객체생성 
client = OpenAI(api_key=api_key)

# instructions
INGREDIENT_INSTRUCTIONS = '''
당신은 식재료 인식 전문가입니다. 냉장고 사진에 보이는 식재료 이름만 한국어로 알려주세요.
반드시 ["양배추", "당근"] 같은 JSON 배열 하나만 답하세요.
'''

class Dish(BaseModel):
    title: str              # 요리 이름
    description: str        # 한 줄 소개
    cook_time: int          # 조리 시간 (분)
    difficulty: str         # 쉬움 / 보통 / 어려움
    ingredients: list[str]  # 필요한 재료
    missing: list[str]      # 필요한데 없는 재료


class RecommendResult(BaseModel):
    main: list[Dish]        # 추천 요리 2가지
    more: list[Dish]        # 추천 요리 더 보기 3가지


RECOMMEND_INSTRUCTIONS = '''
당신은 1~2인 가구를 위한 요리 추천 전문가입니다.
사용자가 가진 재료로, 선택한 요리 분류 안에서 만들 수 있는 요리를 추천합니다.
main에는 가장 잘 맞는 요리 2개, more에는 다른 후보 3개를 넣습니다.
cook_time은 분 단위 숫자, difficulty는 쉬움/보통/어려움 중 하나로 씁니다.
missing에는 요리에 필요하지만 사용자에게 없는 재료를 넣습니다.
실제로 있는 요리만 추천합니다.
'''

class SideDish(BaseModel):
    kind: str               # 국·찌개 / 반찬 / 샐러드
    title: str              # 요리 이름
    uses_leftover: bool     # 남은 재료로 만들 수 있으면 True


class RecipeDetail(BaseModel):
    methods: list[str]      # 이 요리에 어울리는 조리법 후보
    method: str             # 이번 레시피에 쓴 조리법
    servings: int           # 몇 인분
    ingredients: list[str]  # 재료와 분량 (예: 달걀 2개)
    steps: list[str]        # 조리 순서
    side_dishes: list[SideDish]


DETAIL_INSTRUCTIONS = '''
당신은 1~2인 가구를 위한 요리 전문가입니다.
요청한 요리의 레시피를 1인분 기준으로 알려줍니다.
methods에는 이 요리에 어울리는 조리법(예: 볶음, 찜, 조림, 구이)을 2~4개 넣습니다.
원하는 조리법이 있으면 그 조리법으로, 없으면 가장 어울리는 조리법으로 steps를 작성합니다.
side_dishes에는 국·찌개, 반찬, 샐러드를 하나씩 넣고, 사용자가 가진 재료로 만들 수 있으면 uses_leftover를 true로 합니다.
'''


#-------------------------------------------------------------------
# image_path : 올린 사진의 파일 경로
def detect_ingredients(image_path):
    with open(image_path, 'rb') as f:
        image_data = base64.b64encode(f.read()).decode()
    media_type = mimetypes.guess_type(image_path)[0] or 'image/jpeg'   # jpg, png 구분

    request_options: dict = {
        'model': 'gpt-5.6',
        'instructions': INGREDIENT_INSTRUCTIONS,
        'input': [{
            'role': 'user',
            'content': [
                {'type': 'input_text', 'text': '이 사진의 식재료를 알려주세요.'},
                {'type': 'input_image', 'image_url': f'data:{media_type};base64,{image_data}'},
            ],
        }],
        'max_output_tokens': 300,
    }
    try:
        response = client.responses.create(**request_options)
    except Exception as e:
        print(f'에러코드 : {e}')
        raise
    if not response.output_text.strip():
        raise RuntimeError('응답이 없습니다. 모델이 응답하지 않았습니다.')
    return json.loads(response.output_text)


#-------------------------------------------------------------------
# ingredients : 재료 이름 목록, cuisines : 요리 분류 목록
def recommend_dishes(ingredients, cuisines):
    user_text = f'재료: {", ".join(ingredients)}\n요리 분류: {", ".join(cuisines)}'

    request_options: dict = {
        'model': 'gpt-5.6',
        'instructions': RECOMMEND_INSTRUCTIONS,
        'input': user_text,
        'text_format': RecommendResult,
        'max_output_tokens': 1500,
    }
    try:
        response = client.responses.parse(**request_options)
    except Exception as e:
        print(f'에러코드 : {e}')
        raise
    if response.output_parsed is None:
        raise RuntimeError('응답이 없습니다. 모델이 응답하지 않았습니다.')
    return response.output_parsed

#-------------------------------------------------------------------
# title : 요리 이름, have : 가진 재료 목록, method : 원하는 조리법 (없으면 None)
def recipe_detail(title, have, method):
    user_text = f'요리: {title}\n가진 재료: {", ".join(have)}\n원하는 조리법: {method or "가장 어울리는 조리법"}'

    request_options: dict = {
        'model': 'gpt-5.6',
        'instructions': DETAIL_INSTRUCTIONS,
        'input': user_text,
        'text_format': RecipeDetail,
        'max_output_tokens': 2000,
    }
    try:
        response = client.responses.parse(**request_options)
    except Exception as e:
        print(f'에러코드 : {e}')
        raise
    if response.output_parsed is None:
        raise RuntimeError('응답이 없습니다. 모델이 응답하지 않았습니다.')
    return response.output_parsed


def recipes(request):
    if request.method == 'POST':                        # ① 버튼을 눌러 폼을 보냈을 때
        form = FridgePhotoForm(request.POST, request.FILES)  # 보낸 글자(POST)와 파일(FILES)을 폼에 담기
        if form.is_valid():                             # ② 입력 검사 통과하면
            photo = form.save(commit=False)             # ③ DB에 바로 저장하지 말고 객체만 만들기
            if request.user.is_authenticated:           #    로그인한 사용자라면
                photo.user = request.user               #    누가 올렸는지 기록
            photo.save()                                #    이제 진짜 DB에 저장
            request.session['cuisines'] = form.cleaned_data['cuisines']  # ④ 고른 분류를 세션에 보관
            return redirect(f'/recipes/confirm/{photo.id}/')             # ⑤ STEP 2 주소로 이동
    else:                                               # ⑥ 처음 페이지에 들어왔을 때 (GET)
        form = FridgePhotoForm()                        #    빈 폼 만들기
    return render(request, 'recipes.html', {'form': form})  # ⑦ 화면에 폼 보여 주기


def confirm(request, photo_id):
    photo = get_object_or_404(FridgePhoto, id=photo_id)
    error = None

    if request.method == 'POST':                                  # "이 재료로 추천받기"를 눌렀을 때
        keep_ids = request.POST.getlist('keep')                   # 체크가 남아 있는 재료 id 목록
        photo.detected.set(Ingredient.objects.filter(id__in=keep_ids))   # 체크 해제한 재료는 빠짐

        extra = request.POST.get('extra', '')                     # 직접 추가한 재료 (쉼표로 구분)
        for name in extra.split(','):
            name = name.strip()
            if name:
                ing, _ = Ingredient.objects.get_or_create(name=name, defaults={'category': 'etc'})
                photo.detected.add(ing)
        if request.POST.get('save_fridge') and request.user.is_authenticated:   # 내 냉장고에 저장
            for ing in photo.detected.all():
                FridgeItem.objects.get_or_create(user=request.user, ingredient=ing)
        request.session.pop(f'result_{photo.id}', None)          # 재료를 고쳤으면 예전 추천 지우기
        return redirect(f'/recipes/result/{photo.id}/') 

    if not photo.detected.exists():                      # 이미 인식한 사진이면 API 다시 안 부름
        try:
            names = detect_ingredients(photo.image.path) # AI로 재료 인식
            for name in names:
                ing, _ = Ingredient.objects.get_or_create(name=name, defaults={'category': 'etc'})
                photo.detected.add(ing)                  # 사진에 인식된 재료 연결
        except Exception as e:
            error = f'재료 인식에 실패했어요: {e}'

    return render(request, 'rconfirm.html', {
        'photo': photo,
        'ingredients': photo.detected.all(),
        'error': error,
    })


def result(request, photo_id):
    photo = get_object_or_404(FridgePhoto, id=photo_id)
    labels = dict(Recipe.CUISINE_CHOICES)                        # {'ko': '한식', ...}
    cuisines = [labels[c] for c in request.session.get('cuisines', [])]
    ingredients = [ing.name for ing in photo.detected.all()]

    key = f'result_{photo_id}'                                   # 사진마다 추천 결과 따로 보관
    data = request.session.get(key)
    error = None
    if data is None:                                             # 처음 볼 때만 API 호출
        try:
            data = recommend_dishes(ingredients, cuisines).model_dump()
            request.session[key] = data
        except Exception as e:
            error = f'요리 추천에 실패했어요: {e}'

    return render(request, 'rresult.html', {
        'photo': photo,
        'ingredients': ingredients,
        'cuisines': cuisines,
        'data': data,
        'error': error,
    })


def detail(request, photo_id, idx):
    photo = get_object_or_404(FridgePhoto, id=photo_id)
    data = request.session.get(f'result_{photo_id}')
    if data is None:                                        # 추천 결과가 없으면 STEP 3으로
        return redirect(f'/recipes/result/{photo_id}/')

    dishes = data['main'] + data['more']                    # 0~1번: 추천 2가지, 2~4번: 더 보기
    if idx >= len(dishes):
        return redirect(f'/recipes/result/{photo_id}/')
    dish = dishes[idx]

    method = request.GET.get('method')                      # 조리법 버튼을 누르면 ?method=찜
    have = [ing.name for ing in photo.detected.all()]

    key = f'detail_{photo_id}_{idx}_{method}'               # 요리·조리법마다 따로 보관
    info = request.session.get(key)
    error = None
    if info is None:
        try:
            info = recipe_detail(dish['title'], have, method).model_dump()
            request.session[key] = info
        except Exception as e:
            error = f'레시피를 불러오지 못했어요: {e}'

    return render(request, 'rdetail.html', {
        'photo': photo,
        'idx': idx,
        'dish': dish,
        'info': info,
        'error': error,
    })


#-------------------------------------------------------------------
# 메뉴 직접 입력 : 먹고 싶은 요리 이름을 입력하면 바로 레시피 보여 주기
def direct(request):
    q = request.GET.get('q', '').strip()                    # 입력한 요리 이름 (예: 김치찌개, 생선)
    method = request.GET.get('method')                      # 조리법 버튼을 누르면 ?method=찜

    have = []                                               # 로그인했으면 내 냉장고 재료와 비교
    if request.user.is_authenticated:
        have = [f.ingredient.name for f in FridgeItem.objects.filter(user=request.user).select_related('ingredient')]

    info = None
    error = None
    if q:
        key = f'direct_{q}_{method}'                        # 요리·조리법마다 따로 보관
        info = request.session.get(key)
        if info is None:
            try:
                info = recipe_detail(q, have, method).model_dump()
                request.session[key] = info
            except Exception as e:
                error = f'레시피를 불러오지 못했어요: {e}'

    names = []                                              # 재료 이름만 ('달걀 2개' → '달걀')
    missing = []                                            # 내 냉장고에 없는 재료
    if info:
        for i in info['ingredients']:
            name = i.split()[0]
            names.append(name)
            if have and not any(h in name or name in h for h in have):
                missing.append(name)

    return render(request, 'rdirect.html', {
        'q': q,
        'info': info,
        'error': error,
        'have': have,
        'missing': missing,
        'buy_items': missing if have else names,            # 냉장고 정보가 없으면 재료 전부
    })
