from django.shortcuts import render
from django.db.models import Count
from recipes.models import Recipe
from shop.models import Product
from board.models import Review, MemberRecipe
from board.views import POPULAR_MIN_LIKES


def home(request):
    # ④ 오늘의 추천 · 15분 요리 : 조리 시간이 짧은 요리부터 4개
    today_recipes = Recipe.objects.order_by('cook_time', '-created_at')[:4]

    # ⑤ 할인 밀키트 : 할인가가 있는 밀키트 4개
    sale_kits = Product.objects.filter(type='mealkit', sale_price__isnull=False).order_by('-created_at')[:4]
    max_discount = max([p.discount_rate for p in sale_kits], default=0)

    # ⑥ 인기 회원 레시피 TOP 3 : 좋아요가 기준 이상인 레시피 중 많은 순
    top3 = (MemberRecipe.objects.annotate(like_n=Count('likes'))
            .filter(like_n__gte=POPULAR_MIN_LIKES)
            .order_by('-like_n', '-created_at')[:3])

    # ⑦ 최신 사용후기 4개
    reviews = Review.objects.order_by('-created_at')[:4]

    return render(request, 'home.html', {
        'today_recipes': today_recipes,
        'sale_kits': sale_kits,
        'max_discount': max_discount,
        'top3': top3,
        'reviews': reviews,
    })
