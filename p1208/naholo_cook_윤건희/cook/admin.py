"""관리자 페이지(/admin/) 설정 — 레시피 · 상품 · 후기 · 주문을 여기서 추가 · 수정 · 삭제"""
from django.contrib import admin
from .models import Recipe, Product, Review, FridgePhoto, Order, OrderItem
from .models import MyList

@admin.register(MyList)
class MyListAdmin(admin.ModelAdmin):
    list_display = ('id', 'ingredients', 'created_at')  







@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'minutes', 'kcal', 'level', 'views']
    list_filter = ['category', 'level']
    search_fields = ['name', 'ingredients']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'kind', 'price', 'unit', 'badge', 'sold']
    list_filter = ['kind']
    search_fields = ['name', 'ingredient']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['nickname', 'rating', 'household', 'recipe', 'product', 'created']
    list_filter = ['rating', 'household']


@admin.register(FridgePhoto)
class FridgePhotoAdmin(admin.ModelAdmin):
    list_display = ['id', 'detected', 'mode', 'created']


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'phone', 'total', 'created']
    inlines = [OrderItemInline]
