from datetime import date
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Count, F
from recipes.models import Ingredient
from shop.models import Order
from board.models import Review, MemberRecipe
from .models import FridgeItem
from .forms import FridgeItemForm


def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)                  # 가입하면 바로 로그인
            return redirect('/home/')
    else:
        form = UserCreationForm()
    return render(request, 'msignup.html', {'form': form})


@login_required
def mypage(request):
    # 내 냉장고에 재료 추가
    if request.method == 'POST':
        form = FridgeItemForm(request.POST)
        if form.is_valid():
            ing, _ = Ingredient.objects.get_or_create(
                name=form.cleaned_data['name'].strip(), defaults={'category': 'etc'})
            FridgeItem.objects.update_or_create(  # 이미 있는 재료면 유통기한만 바꾸기
                user=request.user, ingredient=ing,
                defaults={'expires_on': form.cleaned_data['expires_on']})
            return redirect('/mypage/mypage/')
    else:
        form = FridgeItemForm()

    # 유통기한이 가까운 재료부터 (유통기한 없는 재료는 맨 뒤)
    fridge = (FridgeItem.objects.filter(user=request.user).select_related('ingredient')
              .order_by(F('expires_on').asc(nulls_last=True), 'added_at'))
    today = date.today()
    for item in fridge:
        item.days_left = (item.expires_on - today).days if item.expires_on else None

    orders = Order.objects.filter(user=request.user).prefetch_related('items').order_by('-created_at')[:10]
    my_reviews = Review.objects.filter(user=request.user).order_by('-created_at')
    my_recipes = (MemberRecipe.objects.filter(user=request.user)
                  .annotate(like_n=Count('likes')).order_by('-created_at'))

    return render(request, 'mypage.html', {
        'form': form,
        'fridge': fridge,
        'orders': orders,
        'my_reviews': my_reviews,
        'my_recipes': my_recipes,
    })


@login_required
def fridge_delete(request, item_id):
    if request.method == 'POST':
        get_object_or_404(FridgeItem, id=item_id, user=request.user).delete()
    return redirect('/mypage/mypage/')
