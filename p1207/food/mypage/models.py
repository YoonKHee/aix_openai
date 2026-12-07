from django.db import models
from django.conf import settings


class FridgeItem(models.Model):   # 내 냉장고
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    ingredient = models.ForeignKey('recipes.Ingredient', on_delete=models.CASCADE)
    expires_on = models.DateField(null=True, blank=True)   # 유통기한
    added_at = models.DateTimeField(auto_now_add=True)     # 냉장고에 넣은 날짜

    class Meta:
        unique_together = ('user', 'ingredient')

    def __str__(self):
        return f'{self.user} - {self.ingredient}'
