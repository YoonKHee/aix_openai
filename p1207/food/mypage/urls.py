from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'mypage'
urlpatterns = [
    path('mypage/', views.mypage, name='mypage'),
    path('signup/', views.signup, name='signup'),
    path('login/', auth_views.LoginView.as_view(template_name='mlogin.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('fridge/delete/<int:item_id>/', views.fridge_delete, name='fridge_delete'),
]
