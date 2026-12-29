from django.contrib import admin
from django.utils.html import format_html

from apps.common.models import Category, Subcategory

from .models import Family, Membership, Transaction


class SubcategoryInline(admin.TabularInline):
    model = Subcategory
    extra = 0
    prepopulated_fields = {'slug': ('name',)}
    fields = ('name', 'slug', 'created_at')
    readonly_fields = ('created_at',)


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0
    autocomplete_fields = ('user',)
    fields = ('user', 'role', 'created_at')
    readonly_fields = ('created_at',)


@admin.register(Family)
class FamilyAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'slug',
        'invite_code',
        'opening_balance',
        'created_by',
        'members_count',
        'transactions_count',
        'created_at',
    )
    list_filter = ('created_at', 'created_by')
    search_fields = ('name', 'slug', 'invite_code', 'created_by__username')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at', 'updated_at')
    autocomplete_fields = ('created_by',)
    inlines = (MembershipInline,)

    fieldsets = (
        (
            'Основное',
            {
                'fields': ('name', 'slug', 'invite_code', 'opening_balance', 'created_by'),
            },
        ),
        (
            'Служебное',
            {
                'classes': ('collapse',),
                'fields': ('created_at', 'updated_at'),
            },
        ),
    )

    @admin.display(description='Участников')
    def members_count(self, obj: Family) -> int:
        return obj.memberships.count()

    @admin.display(description='Операций')
    def transactions_count(self, obj: Family) -> int:
        return obj.transactions.count()


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'family', 'role', 'created_at')
    list_filter = ('role', 'family', 'created_at')
    search_fields = ('user__username', 'family__name', 'family__slug')
    autocomplete_fields = ('user', 'family')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('icon_preview', 'name', 'kind', 'slug', 'subcategories_count', 'created_at')
    list_display_links = ('name',)
    list_filter = ('kind', 'created_at')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('kind', 'name')
    readonly_fields = ('created_at', 'updated_at', 'icon_preview')
    inlines = (SubcategoryInline,)

    fieldsets = (
        (
            'Основное',
            {
                'fields': ('name', 'slug', 'kind'),
            },
        ),
        (
            'Оформление',
            {
                'fields': ('icon', 'icon_preview'),
            },
        ),
        (
            'Служебное',
            {
                'classes': ('collapse',),
                'fields': ('created_at', 'updated_at'),
            },
        ),
    )

    @admin.display(description='Подкатегорий')
    def subcategories_count(self, obj: Category) -> int:
        return obj.subcategories.count()

    @admin.display(description='Иконка')
    def icon_preview(self, obj: Category) -> str:
        if not obj.icon:
            return '—'
        return format_html(
            '<img src="{}" alt="{}" style="width:24px;height:24px;object-fit:contain;">',
            obj.icon.url,
            obj.name,
        )


@admin.register(Subcategory)
class SubcategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'category_kind', 'slug', 'created_at')
    list_display_links = ('name',)
    list_filter = ('category__kind', 'category', 'created_at')
    search_fields = ('name', 'slug', 'category__name')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('category__name', 'name')
    readonly_fields = ('created_at', 'updated_at')

    @admin.display(description='Тип', ordering='category__kind')
    def category_kind(self, obj: Subcategory) -> str:
        return obj.category.get_kind_display()


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'family', 'user', 'category', 'subcategory', 'amount', 'note')
    list_filter = ('family', 'category__kind', 'category', 'created_at')
    search_fields = (
        'user__username',
        'family__name',
        'category__name',
        'subcategory__name',
        'note',
    )
    autocomplete_fields = ('family', 'user', 'category')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'