from django.db import models
from django.conf import settings


class Product(models.Model):
    TYPE_CHOICES = [('grocery', '식재료'), ('mealkit', '밀키트')]

    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    name = models.CharField(max_length=100)
    price = models.PositiveIntegerField()
    sale_price = models.PositiveIntegerField(null=True, blank=True)        # 파격 할인가
    image = models.ImageField(upload_to='products/', blank=True)
    servings = models.PositiveIntegerField(default=1, help_text='인분')
    cook_time = models.PositiveIntegerField(null=True, blank=True, help_text='분 (밀키트만)')
    description = models.TextField(blank=True, default='')
    ingredient = models.ForeignKey('recipes.Ingredient', on_delete=models.SET_NULL, null=True, blank=True)  # 식재료일 때
    recipe = models.ForeignKey('recipes.Recipe', on_delete=models.SET_NULL, null=True, blank=True)          # 밀키트일 때
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    @property
    def final_price(self):                      # 실제 결제 가격
        return self.sale_price if self.sale_price else self.price

    @property
    def discount_rate(self):                    # 할인율 (%)
        if self.sale_price and self.sale_price < self.price:
            return round((self.price - self.sale_price) * 100 / self.price)
        return 0


class CartItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    @property
    def subtotal(self):
        return self.product.final_price * self.quantity


class Order(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    total = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user} - {self.total}원'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    name = models.CharField(max_length=100)     # 상품이 지워져도 주문 기록이 남도록 이름 저장
    price = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField()
