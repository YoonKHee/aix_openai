from django.db import models
from django.conf import settings


class Review(models.Model):   # 사용후기
    RATING_CHOICES = [(i, f'{i}점') for i in range(1, 6)]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    recipe = models.ForeignKey('recipes.Recipe', on_delete=models.SET_NULL, null=True, blank=True)
    dish_title = models.CharField(max_length=100, default='')          # AI가 추천한 요리 이름 (DB에 없는 요리도 후기 가능)
    rating = models.PositiveSmallIntegerField(choices=RATING_CHOICES, default=5)
    image = models.ImageField(upload_to='reviews/')        # 완성 사진
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.dish_title} - {self.user}'

    @property
    def stars(self):
        return '★' * self.rating + '☆' * (5 - self.rating)


class MemberRecipe(models.Model):   # 회원 레시피
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=100)
    ingredients = models.TextField(default='', help_text='재료 (한 줄에 하나)')
    content = models.TextField(help_text='조리 순서')
    image = models.ImageField(upload_to='member_recipes/', blank=True)
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='liked_recipes', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
