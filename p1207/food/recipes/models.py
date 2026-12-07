from django.db import models
from django.conf import settings


class Ingredient(models.Model):
    CATEGORY_CHOICES = [
        ('veg', '채소'), ('meat', '육류'), ('sea', '해산물'),
        ('sauce', '조미료'), ('etc', '기타'),
    ]
    name = models.CharField(max_length=50, unique=True) # 재료이름
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES) # 재료 카테고리

    def __str__(self):
        return self.name


class Recipe(models.Model):
    CUISINE_CHOICES = [
        ('ko', '한식'), ('jp', '일식'), ('cn', '중식'), ('west', '양식'), ('etc', '기타'),
    ]
    METHOD_CHOICES = [
        ('fry', '튀김'), ('steam', '찜'), ('braise', '조림'),
        ('grill', '구이'), ('stirfry', '볶음'), ('etc', '기타'),
    ]
    DIFFICULTY_CHOICES = [('easy', '쉬움'), ('normal', '보통'), ('hard', '어려움')]

    title = models.CharField(max_length=100) # 요리주제
    cuisine = models.CharField(max_length=10, choices=CUISINE_CHOICES) # 요리종류
    method = models.CharField(max_length=10, choices=METHOD_CHOICES) # 조리방법
    cook_time = models.PositiveIntegerField(help_text='분') # 요리시간
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES) # 요리 난이도
    servings = models.PositiveIntegerField(default=1) # 요리 시간
    image = models.ImageField(upload_to='recipes/', blank=True)   # 완성 예시 사진
    description = models.TextField(blank=True) # 요리 설명
    steps = models.TextField()                                     # 조리 순서
    ingredients = models.ManyToManyField(Ingredient, through='RecipeIngredient') # 요리 재료
    side_dishes = models.ManyToManyField('self', symmetrical=False, blank=True)  # 곁들임 요리
    created_at = models.DateTimeField(auto_now_add=True) # 완성시간

    def __str__(self):
        return self.title


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE) # 레시피
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE) # 레시피 재료
    amount = models.CharField(max_length=30)   # 예: 200g, 1/2개

    def __str__(self):
        return f'{self.recipe} - {self.ingredient}'


class FridgePhoto(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True) # 이름
    image = models.ImageField(upload_to='fridge/') # 사진
    detected = models.ManyToManyField(Ingredient, blank=True)   # 인식된 재료
    uploaded_at = models.DateTimeField(auto_now_add=True) # 업로드 날짜