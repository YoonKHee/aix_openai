from django import forms
from .models import Review, MemberRecipe


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['dish_title', 'rating', 'image', 'content']
        labels = {
            'dish_title': '만든 요리',
            'rating': '별점',
            'image': '완성 사진',
            'content': '후기',
        }


class MemberRecipeForm(forms.ModelForm):
    class Meta:
        model = MemberRecipe
        fields = ['title', 'ingredients', 'content', 'image']
        labels = {
            'title': '레시피 이름',
            'ingredients': '재료 (한 줄에 하나)',
            'content': '조리 순서',
            'image': '완성 사진',
        }
