from django.urls import path
from . import views

app_name = 'shop'
urlpatterns = [
    path('shop/', views.shop, name='shop'),
    path('detail/<int:pid>/', views.product_detail, name='detail'),
    path('cart/', views.cart, name='cart'),
    path('cart/add/<int:pid>/', views.cart_add, name='cart_add'),
    path('cart/update/<int:item_id>/', views.cart_update, name='cart_update'),
    path('cart/delete/<int:item_id>/', views.cart_delete, name='cart_delete'),
    path('order/', views.order, name='order'),
]
