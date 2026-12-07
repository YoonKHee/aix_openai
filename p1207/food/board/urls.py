from django.urls import path
from . import views

app_name = 'board'
urlpatterns = [
    path('blist/', views.post_list, name='list'),
    path('review/new/', views.review_create, name='review_create'),
    path('recipe/new/', views.recipe_create, name='recipe_create'),
    path('recipe/<int:pk>/', views.recipe_detail, name='recipe_detail'),
    path('recipe/<int:pk>/like/', views.recipe_like, name='recipe_like'),
]
