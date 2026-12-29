from django.urls import path
from . import views

app_name = 'main'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('families/setup/', views.family_setup, name='family_setup'),
    path('families/switch/<int:family_id>/', views.family_switch, name='family_switch'),
    path('transactions/new/', views.transaction_create, name='transaction_create'),
    path(
        'memberships/<int:membership_id>/toggle-transactions/',
        views.member_toggle_transactions,
        name='member_toggle_transactions',
    ),
    path(
        'memberships/<int:membership_id>/remove/',
        views.member_remove,
        name='member_remove',
    ),
    path('profile/', views.profile, name='profile'),
    path('families/<int:family_id>/leave/', views.family_leave, name='family_leave'),
]
