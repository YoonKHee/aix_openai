"""
나홀로 요리 추천 - 데이터 모델 (cook/models.py)

  Recipe  : 레시피 (재료 · 조리 순서 · 칼로리)
  Product : 판매 상품 (식재료 / 밀키트)
  Review  : 사용후기
  Order · OrderItem : 주문 (배달 요청)
  FridgePhoto : 올린 냉장고 사진과 인식 결과

★ 재료 적는 법 (Recipe.ingredients · Recipe.seasonings)
    '이름:1인분 양:단위' 를 쉼표로 이어서 적어요
    예) '김치:150:g, 밥:1:공기, 계란:1:개'
    → ingredients(주재료)만 냉장고 재료와 비교해서 추천 점수를 매겨요
    → seasonings(양념)는 집에 있다고 보고 점수에서 뺍니다
"""
from django.db import models
from django.templatetags.static import static
from django.conf import settings


def parse_items(text):
    """'김치:150:g, 밥:1:공기' → [{'name': '김치', 'amount': 150.0, 'unit': 'g'}, ...]"""
    items = []
    for chunk in (text or '').split(','):
        parts = [p.strip() for p in chunk.split(':')]
        if not parts[0]:
            continue
        amount = float(parts[1]) if len(parts) > 1 and parts[1] else 0
        unit = parts[2] if len(parts) > 2 else ''
        items.append({'name': parts[0], 'amount': amount, 'unit': unit})
    return items


class Recipe(models.Model):
    CATEGORY = [('한식', '한식'), ('양식', '양식'), ('중식', '중식'), ('간편식', '간편식')]
    LEVEL = [('쉬움', '쉬움'), ('보통', '보통'), ('어려움', '어려움')]

    name = models.CharField('요리 이름', max_length=50)
    category = models.CharField('종류', max_length=10, default='한식')   # 예시 데이터 : 한식 · 양식 … / 공공데이터 : 반찬 · 국&찌개 · 일품 …
    summary = models.CharField('한 줄 소개', max_length=100)
    emoji = models.CharField('대표 이모지', max_length=8, default='🍳')
    color = models.CharField('카드 배경색', max_length=20, default='#fff1e6')
    minutes = models.PositiveIntegerField('조리 시간(분)', default=15)
    kcal = models.PositiveIntegerField('1인분 칼로리', default=300)
    level = models.CharField('난이도', max_length=5, choices=LEVEL, default='쉬움')
    ingredients = models.TextField('주재료 (이름:1인분양:단위, ...)')
    seasonings = models.TextField('양념 (이름:1인분양:단위, ...)', blank=True)
    steps = models.TextField('조리 순서 (한 줄에 한 단계)')
    image = models.FileField('요리 사진', upload_to='recipes/', blank=True,
                             help_text='관리자 페이지에서 사진을 올리면 목록 · 상세에 사진이 나와요 (없으면 이름 썸네일)')
    views = models.PositiveIntegerField('조회수', default=0)
    # [추가] 공공데이터(식약처 레시피 DB)에서 가져온 레시피만 값이 있음 (python manage.py load_recipes)
    source_id = models.CharField('원본 번호 (식약처 RCP_SEQ)', max_length=20, blank=True, db_index=True)
    image_url = models.URLField('원본 사진 주소', max_length=300, blank=True)

    class Meta:
        verbose_name = verbose_name_plural = '레시피'
        ordering = ['-views', 'id']

    def __str__(self):
        return self.name

    # 템플릿에서 recipe.main_items 처럼 쓰는 계산 값
    @property
    def main_items(self):
        return parse_items(self.ingredients)

    @property
    def seasoning_items(self):
        return parse_items(self.seasonings)

    @property
    def main_names(self):
        return [i['name'] for i in self.main_items]

    @property
    def photo_url(self):
        """사진 주소 : 관리자에서 올린 사진 > static/img/recipes/ 의 사진(seed_data.RECIPE_PHOTOS) > 없음"""
        if self.image:
            return self.image.url
        if self.image_url:                 # 공공데이터에서 가져온 사진 주소
            return self.image_url
        from .seed_data import RECIPE_PHOTOS
        f = RECIPE_PHOTOS.get(self.name)
        return static(f'img/recipes/{f}') if f else ''

    @property
    def step_list(self):
        return [s.strip() for s in self.steps.splitlines() if s.strip()]


class Product(models.Model):
    KIND = [('ingredient', '식재료'), ('mealkit', '밀키트')]

    kind = models.CharField('상품 종류', max_length=12, choices=KIND)
    name = models.CharField('상품명', max_length=50)
    ingredient = models.CharField('연결 재료명', max_length=20, blank=True,
                                  help_text='식재료 상품일 때 레시피 재료 이름과 같게 (예: 양파) → 부족 재료 담기에 사용')
    recipe = models.ForeignKey(Recipe, verbose_name='연결 레시피', null=True, blank=True,
                               on_delete=models.SET_NULL, related_name='mealkits')
    price = models.PositiveIntegerField('가격(원)')
    unit = models.CharField('용량 · 구성', max_length=30)
    emoji = models.CharField('대표 이모지', max_length=8, default='🥬')
    color = models.CharField('카드 배경색', max_length=20, default='#eef8ee')
    badge = models.CharField('뱃지 (예: BEST, NEW)', max_length=10, blank=True)
    description = models.CharField('설명', max_length=120, blank=True)
    sold = models.PositiveIntegerField('판매량', default=0)
    image = models.FileField('상품 사진', upload_to='products/', blank=True)

    class Meta:
        verbose_name = verbose_name_plural = '상품'
        ordering = ['-sold', 'id']

    def __str__(self):
        return f'[{self.get_kind_display()}] {self.name}'

    @property
    def photo_url(self):
        """사진 주소 : 올린 상품 사진 > 밀키트면 연결된 레시피 사진 > 없음"""
        if self.image:
            return self.image.url
        return self.recipe.photo_url if self.recipe_id else ''


class Review(models.Model):
    nickname = models.CharField('닉네임', max_length=20)
    rating = models.PositiveSmallIntegerField('별점', default=5)
    content = models.TextField('후기 내용')
    recipe = models.ForeignKey(Recipe, verbose_name='레시피', null=True, blank=True, on_delete=models.SET_NULL)
    product = models.ForeignKey(Product, verbose_name='상품', null=True, blank=True, on_delete=models.SET_NULL)
    household = models.CharField('가구 유형', max_length=10, blank=True)   # 1인 가구 / 신혼부부
    created = models.DateTimeField('작성일', auto_now_add=True)

    class Meta:
        verbose_name = verbose_name_plural = '사용후기'
        ordering = ['-created']

    def __str__(self):
        return f'{self.nickname} ({self.rating}점)'

    @property
    def stars(self):
        return '★' * self.rating + '☆' * (5 - self.rating)

    @property
    def target(self):
        return self.recipe or self.product


class FridgePhoto(models.Model):
    # ImageField 는 Pillow 설치가 필요해서, 설치 없이 되도록 FileField 사용 (확장자는 views.py 에서 확인)
    image = models.FileField('냉장고 사진', upload_to='uploads/')
    detected = models.CharField('인식된 재료', max_length=300, blank=True)
    mode = models.CharField('분석 방식', max_length=10, default='demo')   # ai / demo
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = verbose_name_plural = '냉장고 사진'
        ordering = ['-created']


class Order(models.Model):
    name = models.CharField('받는 분', max_length=20)
    phone = models.CharField('연락처', max_length=20)
    address = models.CharField('배송지', max_length=120)
    request = models.CharField('배송 요청 사항', max_length=100, blank=True)
    total = models.PositiveIntegerField('결제 금액', default=0)
    created = models.DateTimeField('주문일', auto_now_add=True)

    class Meta:
        verbose_name = verbose_name_plural = '주문'
        ordering = ['-created']

    def __str__(self):
        return f'주문 #{self.id} {self.name}'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    name = models.CharField(max_length=50)
    price = models.PositiveIntegerField()
    qty = models.PositiveIntegerField(default=1)

    @property
    def subtotal(self):
        return self.price * self.qty





class MyList(models.Model):
    # user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    session_key = models.CharField(max_length=40)      # 어느 브라우저가 저장했는지
    photo = models.ForeignKey(FridgePhoto, on_delete=models.SET_NULL, null=True, blank=True)  # 올린 사진
    ingredients = models.CharField(max_length=300)              # 찾은 재료 '양파, 당근'
    recipes = models.ManyToManyField(Recipe, blank=True)         # 추천 요리
    created_at = models.DateTimeField(auto_now_add=True)         # 저장 날짜