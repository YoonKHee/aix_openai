"""
cook 앱 주소 목록 (cook/urls.py) = 메뉴 구조도

  /                     홈 (메인페이지)
  /recommend/           냉장고 사진 · 재료 입력 요리 추천
  /recipes/             레시피 목록   /recipes/3/ 레시피 상세
  /shop/                식재료 장보기
  /mealkit/             밀키트
  /reviews/             사용후기 (목록 + 작성)
  /cart/                장바구니      /order/ 주문 · 배달 요청    /order/5/ 주문 완료
  /about/               서비스 소개 (제안 목적 · 핵심 기능 · 메뉴 구조도)
"""
from django.urls import path
from . import views

app_name = 'cook'

urlpatterns = [
    path('', views.home, name='home'),
    path('recommend/', views.recommend, name='recommend'),
    path('recipes/', views.recipe_list, name='recipe_list'),
    path('recipes/<int:pk>/', views.recipe_detail, name='recipe_detail'),
    path('shop/', views.shop, {'kind': 'ingredient'}, name='shop'),
    path('mealkit/', views.shop, {'kind': 'mealkit'}, name='mealkit'),
    path('reviews/', views.reviews, name='reviews'),
    path('cart/', views.cart, name='cart'),
    path('cart/add/', views.cart_add, name='cart_add'),
    path('cart/add-missing/', views.cart_add_missing, name='cart_add_missing'),
    path('cart/update/', views.cart_update, name='cart_update'),
    path('order/', views.order, name='order'),
    path('order/<int:pk>/', views.order_done, name='order_done'),
    path('about/', views.about, name='about'),
    path('mylist/', views.mylist, name='mylist'),
    path('mylist_save/', views.mylist_save, name='mylist_save'),
    path('mylist_delete/<int:pk>/', views.mylist_delete, name='mylist_delete'),
]
