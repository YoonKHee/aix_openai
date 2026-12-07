from django.db import models
from django.conf import settings


class Product(models.Model):
    TYPE_CHOICES = [('grocery', '식재료'), ('mealkit', '밀키트')]

    type = models.CharField(max_length=10, choices=TYPE_CHOICES) # 식재료 or 밀키트
    name = models.CharField(max_length=100) # 재료/밀키트 이름
    price = models.PositiveIntegerField() # 재료/밀키트 가격
    sale_price = models.PositiveIntegerField(null=True, blank=True)   # 파격 할인가
    image = models.ImageField(upload_to='products/', blank=True) # 재료/밀키트 사진
    servings = models.PositiveIntegerField(default=1) # 재료/밀키트 몇 인분
    ingredient = models.ForeignKey('recipes.Ingredient', on_delete=models.SET_NULL, null=True, blank=True)  # 식재료일 때
    recipe = models.ForeignKey('recipes.Recipe', on_delete=models.SET_NULL, null=True, blank=True)          # 밀키트일 때
    created_at = models.DateTimeField(auto_now_add=True) # 데이터 등록시간

    def __str__(self):
        return self.name


class CartItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE) # 이름
    product = models.ForeignKey(Product, on_delete=models.CASCADE) # 생산
    quantity = models.PositiveIntegerField(default=1) # 질