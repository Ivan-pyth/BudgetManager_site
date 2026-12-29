from django.db import models


class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='дата обновления')

    class Meta:
        abstract = True


class Category(BaseModel):
    class Kind(models.TextChoices):
        INCOME = 'income', 'Доход'
        EXPENSE = 'expense', 'Расход'

    name = models.CharField(max_length=100, unique=True, verbose_name='название')
    slug = models.SlugField(max_length=110, unique=True, verbose_name='слаг')
    kind = models.CharField(max_length=10, choices=Kind.choices, verbose_name='тип')
    icon = models.FileField(
        null=True,
        blank=True,
        upload_to='common/categories/icons/',
        verbose_name='иконка',
    )

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'


class Subcategory(BaseModel):
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='subcategories',
        verbose_name='Категория',
    )
    name = models.CharField(max_length=100, unique=True, verbose_name='название')
    slug = models.SlugField(max_length=110, unique=True, verbose_name='слаг')

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Подкатегория'
        verbose_name_plural = 'Подкатегории'