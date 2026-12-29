from django.conf import settings
from django.db import models

from apps.common.models import BaseModel, Category, Subcategory


class Family(BaseModel):
    name = models.CharField(max_length=120, verbose_name='название')
    slug = models.SlugField(max_length=130, unique=True, blank=True, verbose_name='слаг')
    invite_code = models.CharField(max_length=32, unique=True, verbose_name='код приглашения')
    opening_balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='стартовый баланс',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_families',
        verbose_name='Создатель',
    )

    def save(self, *args, **kwargs):
        if not self.slug and self.name:
            base_slug = slugify(self.name, allow_unicode=True) or 'family'
            slug = base_slug
            counter = 1
            while Family.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                counter += 1
                slug = f'{base_slug}-{counter}'
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Семья'
        verbose_name_plural = 'Семьи'


class Membership(BaseModel):
    class Role(models.TextChoices):
        OWNER = 'owner', 'Владелец'
        MEMBER = 'member', 'Участник'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='memberships',
        verbose_name='Пользователь',
    )
    family = models.ForeignKey(
        Family,
        on_delete=models.CASCADE,
        related_name='memberships',
        verbose_name='Семья',
    )
    role = models.CharField(
        max_length=16,
        choices=Role.choices,
        default=Role.MEMBER,
        verbose_name='роль',
    )
    can_add_transactions = models.BooleanField(
        default=False,
        verbose_name='Может добавлять операции',
    )

    def __str__(self):
        return f'{self.user} — {self.family}'

    class Meta:
        unique_together = ('user', 'family')
        verbose_name = 'Участник семьи'
        verbose_name_plural = 'Участники семьи'


class Transaction(BaseModel):
    family = models.ForeignKey(
        Family,
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name='Семья',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name='Пользователь',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='transactions',
        verbose_name='Категория',
    )
    subcategory = models.ForeignKey(
        Subcategory,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='transactions',
        verbose_name='Подкатегория',
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='сумма')
    note = models.CharField(max_length=255, blank=True, verbose_name='комментарий')

    def __str__(self):
        return f'{self.user} — {self.category}: {self.amount}'

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Операция'
        verbose_name_plural = 'Операции'