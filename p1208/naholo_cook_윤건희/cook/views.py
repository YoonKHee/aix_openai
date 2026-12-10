"""
나홀로 요리 추천 - 화면 처리 (cook/views.py)

  함수 하나 = 페이지 하나. 맨 아래 render(request, 'cook/○○.html', {...}) 의 { } 안 값이 템플릿으로 넘어가요.

  장바구니는 로그인 없이 쓸 수 있게 '세션'에 저장해요
    request.session['cart'] = {'상품id': 수량, ...}   (파이썬 dict 와 똑같이 씀)
"""
from django.contrib import messages
from django.core.files.base import ContentFile
from django.db.models import Avg, Q
from django.shortcuts import render, redirect, get_object_or_404

from .models import Recipe, Product, Review, FridgePhoto, Order, OrderItem
from .seed_data import INGREDIENT_WORDS
from .vision import analyze_fridge

ALLOWED_EXT = ('.jpg', '.jpeg', '.png', '.webp')
from django.contrib.auth.decorators import login_required
from cook.models import FridgePhoto, Recipe, MyList      # ← 모델이 있는 앱 이름에 맞추기
from django.core.paginator import Paginator
from django.db.models import Q
from django.urls import reverse





@login_required
def mylist_save(request):
    if request.method != 'POST':
        return redirect('cook:recommend')
    photo = FridgePhoto.objects.filter(pk=request.POST.get('photo') or None).first()
    item = MyList.objects.create(
        session_key=my_key(request),
        photo=photo,
        ingredients=request.POST.get('have', ''),
    )
    item.recipes.set(Recipe.objects.filter(pk__in=request.POST.getlist('rid')))
    messages.success(request, '마이리스트에 저장했어요.')
    return redirect(reverse('cook:recommend') + '#list')     # 재료 찾기 화면의 목록 보기로


@login_required
def mylist(request):
    items = (MyList.objects.filter(session_key=my_key(request))
            .select_related('photo').prefetch_related('recipes').order_by('-created_at'))

    field = request.GET.get('field', 'all')          # 검색 기준 : menu / ing / all
    q = request.GET.get('q', '').strip()             # 검색어
    if q:
        if field == 'menu':
            items = items.filter(recipes__name__icontains=q)
        elif field == 'ing':
            items = items.filter(ingredients__icontains=q)
        else:
            items = items.filter(Q(recipes__name__icontains=q) | Q(ingredients__icontains=q))
        items = items.distinct()                     # 메뉴 2개가 다 걸려도 한 번만

    page = Paginator(items, 5).get_page(request.GET.get('page'))   # 5개씩
    total = page.paginator.count
    for i, item in enumerate(page):                  # 번호 : 최신 글이 가장 큰 번호
        item.no = total - (page.start_index() - 1) - i

    return render(request, 'cook/mylist.html', {'page': page, 'field': field, 'q': q})


@login_required
def mylist_delete(request, pk):
    if request.method == 'POST':
        MyList.objects.filter(pk=pk, session_key=my_key(request)).delete()    # 내 것만 지울 수 있게
    return redirect('cook:mylist')






def my_key(request):
    if not request.session.session_key:      # 처음 온 브라우저면 세션 만들기
        request.session.save()
    return request.session.session_key


# ---------------------------------------------------------------------
# 추천 계산 : 내가 가진 재료(have)와 레시피 주재료가 얼마나 겹치는지
# ---------------------------------------------------------------------
def recommend_recipes(have, count=2):
    have = set(have)
    scored = []
    for r in Recipe.objects.all():
        names = r.main_names
        match = [n for n in names if n in have]
        if not match:
            continue
        missing = [n for n in names if n not in have]
        rate = round(len(match) / len(names) * 100)
        # 일치율이 높을수록, 같으면 겹치는 재료가 많을수록, 같으면 조리 시간이 짧을수록 위로
        scored.append({'recipe': r, 'rate': rate, 'match': match, 'missing': missing,
                    'key': (rate, len(match), -r.minutes)})
    scored.sort(key=lambda x: x['key'], reverse=True)
    for s in scored:
        # 부족 재료 중 우리 쇼핑몰에서 파는 것 (바로 담기 버튼용)
        s['buyable'] = list(Product.objects.filter(kind='ingredient', ingredient__in=s['missing']))
        s['mealkit'] = s['recipe'].mealkits.first()
    return scored[:count]


def parse_names(text):
    """'양파, 당근 감자' → ['양파', '당근', '감자'] (쉼표 · 띄어쓰기 모두 구분)"""
    return [w for w in dict.fromkeys(text.replace(',', ' ').split()) if w]


# ---------------------------------------------------------------------
# 1. 홈 (메인페이지)
# ---------------------------------------------------------------------
def home(request):
    ctx = {
        'today': Recipe.objects.all()[:4],                                   # 오늘의 추천 요리 (조회수 순)
        'quick': Recipe.objects.filter(minutes__lte=10)[:4],                # 10분 완성
        'ingredients': Product.objects.filter(kind='ingredient')[:6],       # 식재료 구매
        'mealkits': Product.objects.filter(kind='mealkit')[:4],             # 밀키트 구매
        'reviews': Review.objects.select_related('recipe', 'product')[:4],  # 사용후기
        'review_avg': Review.objects.aggregate(a=Avg('rating'))['a'] or 0,
        'review_count': Review.objects.count(),
        'recipe_count': Recipe.objects.count(),
        'word_samples': ['양파', '계란', '두부', '애호박', '김치', '감자'],
    }
    return render(request, 'cook/home.html', ctx)


# ---------------------------------------------------------------------
# 2. 요리 추천 (냉장고 사진 업로드 / 재료 직접 입력)
# ---------------------------------------------------------------------
def recommend(request):
    ctx = {'words': INGREDIENT_WORDS}
    have = []

    if request.method == 'POST' and request.FILES.get('photo'):
        # (1) 사진을 올린 경우 → 이미지 분석
        f = request.FILES['photo']
        if not f.name.lower().endswith(ALLOWED_EXT):
            messages.error(request, 'JPG, PNG, WEBP 파일만 올릴 수 있습니다.')
            return redirect('cook:recommend')
        data = f.read()                                   # 사진 내용을 한 번만 읽어서
        if not data:
            messages.error(request, '사진 파일이 비어 있어요. 다시 선택해 주세요.')
            return redirect('cook:recommend')
        have, mode, note = analyze_fridge(data, f.content_type)   # 분석에도 쓰고
        photo = FridgePhoto.objects.create(image=ContentFile(data, name=f.name),   # 저장에도 씀
        detected=', '.join(have), mode=mode)
        ctx.update(photo=photo, mode=mode, note=note)
    elif request.GET.get('have'):
        # (2) 재료를 직접 입력했거나, 인식 결과를 고친 경우 → ?have=양파,당근
        have = parse_names(request.GET['have'])
        if request.GET.get('photo'):
            ctx['photo'] = FridgePhoto.objects.filter(pk=request.GET['photo']).first()
    elif request.GET.get('my'):
        # (3) 마이리스트에서 다시 연 경우 → 저장할 때의 사진, 재료, 추천 요리 그대로
        item = (MyList.objects.filter(pk=request.GET['my'], session_key=my_key(request))
                .select_related('photo').prefetch_related('recipes').first())
        if item:
            have = parse_names(item.ingredients)
            ctx['photo'] = item.photo
            ctx['from_my'] = True
            saved = [r.pk for r in item.recipes.all()]             # 저장했던 요리 번호들
            every = recommend_recipes(have, 1000)                   # 모든 요리의 일치율 계산
            ctx['saved_results'] = [s for s in every if s['recipe'].pk in saved]   # 저장한 요리만
    if have:
        ctx['have'] = have
        ctx['have_text'] = ', '.join(have)
        if 'saved_results' in ctx:
            ctx['results'] = ctx.pop('saved_results')      # 마이리스트 : 저장한 요리 그대로
        else:
            ctx['results'] = recommend_recipes(have, 2)   # ★ 추천 요리 2가지
    mine = MyList.objects.filter(session_key=my_key(request))
    ctx['my_items'] = mine.select_related('photo').prefetch_related('recipes').order_by('-created_at')[:10]  # 최근 10개
    ctx['my_count'] = mine.count()
    return render(request, 'cook/recommend.html', ctx)


# ---------------------------------------------------------------------
# 3. 레시피 목록 · 상세
# ---------------------------------------------------------------------
def recipe_list(request):
    q = request.GET.get('q', '').strip()
    cat = request.GET.get('cat', '')
    sort = request.GET.get('sort', 'popular')
    qs = Recipe.objects.all()
    if q:   # 요리 이름이나 재료로 검색
        qs = qs.filter(Q(name__icontains=q) | Q(ingredients__icontains=q))
    if cat:
        qs = qs.filter(category=cat)
    if sort == 'fast':
        qs = qs.order_by('minutes')
    elif sort == 'light':
        qs = qs.order_by('kcal')
    ctx = {'recipes': qs, 'q': q, 'cat': cat, 'sort': sort, 'cats': list(Recipe.objects.order_by('category').values_list('category', flat=True).distinct())}
    return render(request, 'cook/recipe_list.html', ctx)


def recipe_detail(request, pk):
    r = get_object_or_404(Recipe, pk=pk)
    Recipe.objects.filter(pk=pk).update(views=r.views + 1)   # 조회수 +1
    buy = {p.ingredient: p for p in Product.objects.filter(kind='ingredient', ingredient__in=r.main_names)}
    items = [dict(i, product=buy.get(i['name'])) for i in r.main_items]
    ctx = {
        'r': r, 'items': items,
        'mealkit': r.mealkits.first(),
        'reviews': r.review_set.all()[:5],
        'related': Recipe.objects.filter(category=r.category).exclude(pk=pk)[:3],
    }
    return render(request, 'cook/recipe_detail.html', ctx)


# ---------------------------------------------------------------------
# 4. 식재료 장보기 · 밀키트 (같은 화면, kind 만 다름)
# ---------------------------------------------------------------------
def shop(request, kind):
    sort = request.GET.get('sort', 'best')
    qs = Product.objects.filter(kind=kind)
    if sort == 'low':
        qs = qs.order_by('price')
    elif sort == 'high':
        qs = qs.order_by('-price')
    ctx = {'products': qs, 'kind': kind, 'sort': sort,
        'title': '식재료 장보기' if kind == 'ingredient' else '밀키트'}
    return render(request, 'cook/shop.html', ctx)


# ---------------------------------------------------------------------
# 5. 사용후기
# ---------------------------------------------------------------------
def reviews(request):
    if request.method == 'POST':
        nickname = request.POST.get('nickname', '').strip()
        content = request.POST.get('content', '').strip()
        if not nickname or not content:
            messages.error(request, '닉네임과 후기 내용을 입력해 주세요.')
        else:
            target = request.POST.get('target', '')   # 'r3' = 레시피 3번 / 'p5' = 상품 5번
            Review.objects.create(
                nickname=nickname[:20], content=content,
                rating=max(1, min(5, int(request.POST.get('rating', 5)))),
                household=request.POST.get('household', ''),
                recipe_id=int(target[1:]) if target.startswith('r') else None,
                product_id=int(target[1:]) if target.startswith('p') else None,
            )
            messages.success(request, '후기가 등록되었습니다.')
        return redirect('cook:reviews')

    hh = request.GET.get('hh', '')
    qs = Review.objects.select_related('recipe', 'product')
    if hh:
        qs = qs.filter(household=hh)
    ctx = {'reviews': qs, 'hh': hh,
        'avg': Review.objects.aggregate(a=Avg('rating'))['a'] or 0,
        'recipes': Recipe.objects.order_by('name'), 'products': Product.objects.order_by('kind', 'name')}
    return render(request, 'cook/reviews.html', ctx)


# ---------------------------------------------------------------------
# 6. 장바구니 · 주문
# ---------------------------------------------------------------------
def get_cart(request):
    return request.session.get('cart', {})


def save_cart(request, cart):
    request.session['cart'] = cart
    request.session.modified = True


def cart_items(request):
    cart = get_cart(request)
    products = Product.objects.filter(pk__in=cart.keys())
    items = [{'p': p, 'qty': cart[str(p.pk)], 'subtotal': p.price * cart[str(p.pk)]} for p in products]
    return items, sum(i['subtotal'] for i in items)


def cart_add(request):
    if request.method == 'POST':
        cart = get_cart(request)
        pid = request.POST.get('product')
        if Product.objects.filter(pk=pid).exists():
            cart[pid] = cart.get(pid, 0) + int(request.POST.get('qty', 1))
            save_cart(request, cart)
            messages.success(request, '장바구니에 담았습니다.')
    return redirect(request.POST.get('next') or 'cook:cart')


def cart_add_missing(request):
    """추천 결과의 '부족한 재료 한 번에 담기' 버튼"""
    if request.method == 'POST':
        cart = get_cart(request)
        ids = request.POST.getlist('product')
        for pid in ids:
            if Product.objects.filter(pk=pid).exists():
                cart[pid] = cart.get(pid, 0) + 1
        save_cart(request, cart)
        messages.success(request, f'필요한 재료 {len(ids)}개를 장바구니에 담았습니다.')
    return redirect('cook:cart')


def cart_update(request):
    if request.method == 'POST':
        cart = get_cart(request)
        pid = request.POST.get('product')
        qty = int(request.POST.get('qty', 0))
        if qty <= 0:
            cart.pop(pid, None)
        else:
            cart[pid] = qty
        save_cart(request, cart)
    return redirect('cook:cart')


DELIVERY_FEE = 3000        # 배송비
FREE_DELIVERY = 30000      # 이 금액 이상이면 무료 배송


def cart(request):
    items, total = cart_items(request)
    fee = 0 if total >= FREE_DELIVERY or total == 0 else DELIVERY_FEE
    ctx = {'items': items, 'total': total, 'fee': fee, 'pay': total + fee,
        'free_left': max(0, FREE_DELIVERY - total), 'FREE_DELIVERY': FREE_DELIVERY,
        'suggest': Product.objects.filter(kind='mealkit').exclude(pk__in=get_cart(request).keys())[:3]}
    return render(request, 'cook/cart.html', ctx)


def order(request):
    items, total = cart_items(request)
    if not items:
        messages.error(request, '장바구니가 비어 있습니다.')
        return redirect('cook:cart')
    fee = 0 if total >= FREE_DELIVERY else DELIVERY_FEE
    if request.method == 'POST':
        name, phone, address = (request.POST.get(k, '').strip() for k in ('name', 'phone', 'address'))
        if not (name and phone and address):
            messages.error(request, '받는 분 · 연락처 · 배송지를 모두 입력해 주세요.')
        else:
            o = Order.objects.create(name=name, phone=phone, address=address,
                                request=request.POST.get('request', ''), total=total + fee)
            for i in items:
                OrderItem.objects.create(order=o, product=i['p'], name=i['p'].name, price=i['p'].price, qty=i['qty'])
                Product.objects.filter(pk=i['p'].pk).update(sold=i['p'].sold + i['qty'])
            save_cart(request, {})
            return redirect('cook:order_done', pk=o.pk)
    return render(request, 'cook/order.html', {'items': items, 'total': total, 'fee': fee, 'pay': total + fee})


def order_done(request, pk):
    return render(request, 'cook/order_done.html', {'o': get_object_or_404(Order, pk=pk)})


# ---------------------------------------------------------------------
# 7. 서비스 소개 (제안 목적 · 핵심 기능 · 메뉴 구조도)
# ---------------------------------------------------------------------
def about(request):
    return render(request, 'cook/about.html')
