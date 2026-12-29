from django import forms
from django.contrib.auth import get_user_model

from apps.common.models import Category, Subcategory
from apps.main.models import Family, Transaction

User = get_user_model()


class ProfileNameForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name',)
        labels = {
            'first_name': 'Имя',
        }
        widgets = {
            'first_name': forms.TextInput(attrs={'placeholder': 'Ваше имя'}),
        }


class FamilyCreateForm(forms.ModelForm):
    class Meta:
        model = Family
        fields = ['name']
        labels = {
            'name': 'Название семьи',
        }
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Написать имя семьи'}),
        }


class FamilyJoinForm(forms.Form):
    invite_code = forms.CharField(
        max_length=32,
        label='Код приглашения',
        widget=forms.TextInput(attrs={'placeholder': 'Введи код семьи'}),
    )


class TransactionForm(forms.ModelForm):
    kind = forms.ChoiceField(
        choices=Category.Kind.choices,
        label='Тип операции',
        required=False,
    )

    class Meta:
        model = Transaction
        fields = ('kind', 'category', 'subcategory', 'amount', 'note')
        widgets = {
            'amount': forms.NumberInput(attrs={'step': '0.01', 'min': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        categories = Category.objects.order_by('kind', 'name')
        subcategories = Subcategory.objects.select_related('category').order_by('category__name', 'name')

        self.fields['category'].queryset = categories
        self.fields['subcategory'].queryset = subcategories
        self.fields['subcategory'].required = False

        selected_kind = (
            self.data.get('kind')
            or (self.instance.category.kind if self.instance.pk and self.instance.category_id else None)
            or Category.Kind.EXPENSE
        )
        self.fields['kind'].initial = selected_kind

        if self.data.get('kind') in dict(Category.Kind.choices):
            self.fields['category'].queryset = categories.filter(kind=self.data['kind'])

    def clean(self):
        cleaned = super().clean()
        kind = cleaned.get('kind')
        category = cleaned.get('category')
        subcategory = cleaned.get('subcategory')

        if category and kind and category.kind != kind:
            self.add_error('category', 'Категория не подходит под выбранный тип операции.')

        if subcategory and category and subcategory.category_id != category.id:
            self.add_error('subcategory', 'Подкатегория относится к другой категории.')

        return cleaned