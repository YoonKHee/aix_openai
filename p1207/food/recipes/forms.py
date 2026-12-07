from django import forms
from .models import FridgePhoto, Recipe


class FridgePhotoForm(forms.ModelForm):
    cuisines = forms.MultipleChoiceField(
        choices=Recipe.CUISINE_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        label='요리 분류',
    )

    class Meta:
        model = FridgePhoto
        fields = ['image']
        labels = {'image': '냉장고 야채칸 사진'}