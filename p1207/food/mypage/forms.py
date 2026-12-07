from django import forms


class FridgeItemForm(forms.Form):
    name = forms.CharField(label='재료 이름', max_length=50)
    expires_on = forms.DateField(
        label='유통기한', required=False,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
