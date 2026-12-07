from django.db import models
from django.conf import settings


class Review(models.Model):   # 사용후기
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE) # 유저 이름
    recipe = models.ForeignKey('recipes.Recipe', on_delete=models.CASCADE) # 레시피
    image = models.ImageField(upload_to='reviews/')   # 완성 사진
    content = models.TextField() # 내용
    created_at = models.DateTimeField(auto_now_add=True) # 등록한 시간


class MemberRecipe(models.Model):   # 회원 레시피
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE) # 유저 이름
    title = models.CharField(max_length=100) # 요리 제목
    content = models.TextField()  # 요리내용
    image = models.ImageField(upload_to='member_recipes/', blank=True) # 요리 이미지
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='liked_recipes', blank=True) # 좋아요수
    created_at = models.DateTimeField(auto_now_add=True) # 등록한 시간

    def __str__(self):
        return self.title