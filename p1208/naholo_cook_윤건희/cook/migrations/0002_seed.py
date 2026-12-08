"""
처음 migrate 할 때 예시 데이터(레시피 · 상품 · 후기)를 넣는 마이그레이션
  내용은 cook/seed_data.py 에서 고치기 (이미 migrate 한 뒤라면 관리자 페이지에서 고치거나,
  db.sqlite3 를 지우고 다시 python manage.py migrate)
"""
from django.db import migrations


def seed(apps, schema_editor):
    from cook.seed_data import RECIPES, PRODUCTS, REVIEWS
    Recipe = apps.get_model('cook', 'Recipe')
    Product = apps.get_model('cook', 'Product')
    Review = apps.get_model('cook', 'Review')
    if Recipe.objects.exists():
        return
    views = len(RECIPES) * 40
    by_name = {}
    for i, (name, cat, summary, emoji, color, minutes, kcal, level, ing, sea, steps) in enumerate(RECIPES):
        by_name[name] = Recipe.objects.create(
            name=name, category=cat, summary=summary, emoji=emoji, color=color, minutes=minutes,
            kcal=kcal, level=level, ingredients=ing, seasonings=sea, steps=steps, views=views - i * 37 % 500)
    prods = {}
    for kind, name, ingr, rec, price, unit, emoji, color, badge, desc, sold in PRODUCTS:
        prods[name] = Product.objects.create(
            kind=kind, name=name, ingredient=ingr, recipe=by_name.get(rec), price=price, unit=unit,
            emoji=emoji, color=color, badge=badge, description=desc, sold=sold)
    for nick, rating, content, rec, prod, hh in REVIEWS:
        Review.objects.create(nickname=nick, rating=rating, content=content, household=hh,
                              recipe=by_name.get(rec), product=prods.get(prod))


class Migration(migrations.Migration):
    dependencies = [('cook', '0001_initial')]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
