import secrets
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from apps.common.models import Category
from .forms import FamilyCreateForm, FamilyJoinForm, ProfileNameForm, TransactionForm
from .models import Family, Membership, Transaction


def _get_active_family(request):
    memberships = (
        Membership.objects.filter(user=request.user)
        .select_related('family')
        .order_by('id')
    )
    if not memberships.exists():
        return None, memberships

    active_id = request.session.get('active_family_id')
    current = memberships.filter(family_id=active_id).first()
    if current is None:
        current = memberships.first()
        request.session['active_family_id'] = current.family_id

    return current.family, memberships


def _can_manage_family(user, family) -> bool:
    if family.created_by_id == user.id:
        return True
    return Membership.objects.filter(
        user=user,
        family=family,
        role=Membership.Role.OWNER,
    ).exists()


def _can_add_transactions(user, family) -> bool:
    if _can_manage_family(user, family):
        return True
    return Membership.objects.filter(
        user=user,
        family=family,
        can_add_transactions=True,
    ).exists()


def _unique_slug(base_text):
    base_slug = slugify(base_text, allow_unicode=True) or 'family'
    slug = base_slug
    counter = 2
    while Family.objects.filter(slug=slug).exists():
        slug = f'{base_slug}-{counter}'
        counter += 1
    return slug


def _unique_invite_code():
    while True:
        code = secrets.token_urlsafe(6)
        if not Family.objects.filter(invite_code=code).exists():
            return code


@login_required
def dashboard(request):
    family, memberships = _get_active_family(request)
    if family is None:
        return redirect('main:family_setup')

    family_memberships = (
        Membership.objects.filter(family=family)
        .select_related('user')
        .order_by('id')
    )

    transactions_qs = Transaction.objects.filter(family=family).select_related(
        'user', 'category', 'subcategory'
    )

    expenses_qs = transactions_qs.filter(category__kind=Category.Kind.EXPENSE)
    incomes_qs = transactions_qs.filter(category__kind=Category.Kind.INCOME)

    total_expense = expenses_qs.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    total_income = incomes_qs.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    opening_balance = getattr(family, 'opening_balance', Decimal('0.00')) or Decimal('0.00')
    balance = opening_balance + total_income - total_expense

    spent_by_user = (
        expenses_qs.values('user__username')
        .annotate(total=Sum('amount'))
        .order_by('-total')
    )

    category_breakdown = (
        transactions_qs.values('category__name', 'category__kind')
        .annotate(total=Sum('amount'))
        .order_by('-total')
    )

    context = {
        'family': family,
        'memberships': memberships,
        'family_memberships': family_memberships,
        'can_manage_family': _can_manage_family(request.user, family),
        'can_add_transactions': _can_add_transactions(request.user, family),
        'transactions': transactions_qs[:30],
        'total_income': total_income,
        'total_expense': total_expense,
        'balance': balance,
        'spent_by_user': spent_by_user,
        'category_breakdown': category_breakdown,
    }
    return render(request, 'main/dashboard.html', context)


@login_required
def profile(request):
    memberships = (
        Membership.objects.filter(user=request.user)
        .select_related('family')
        .order_by('id')
    )

    if request.method == 'POST':
        profile_form = ProfileNameForm(request.POST, instance=request.user)
        if profile_form.is_valid():
            profile_form.save()
            messages.success(request, 'Имя обновлено.')
            return redirect('main:profile')
    else:
        profile_form = ProfileNameForm(instance=request.user)

    user_tx_qs = Transaction.objects.filter(user=request.user).select_related('family', 'category')
    user_total_expense = (
        user_tx_qs.filter(category__kind=Category.Kind.EXPENSE)
        .aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
    )

    return render(
        request,
        'main/profile.html',
        {
            'profile_form': profile_form,
            'memberships': memberships,
            'user_tx_count': user_tx_qs.count(),
            'user_total_expense': user_total_expense,
            'recent_user_transactions': user_tx_qs[:15],
        },
    )


@login_required
def family_setup(request):
    create_form = FamilyCreateForm()
    join_form = FamilyJoinForm()
    join_error = None

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'create':
            create_form = FamilyCreateForm(request.POST)
            if create_form.is_valid():
                family = create_form.save(commit=False)
                if not family.slug:
                    family.slug = _unique_slug(family.name)
                family.invite_code = _unique_invite_code()
                family.created_by = request.user
                family.save()

                Membership.objects.create(
                    user=request.user,
                    family=family,
                    role=Membership.Role.OWNER,
                    can_add_transactions=True,
                )
                request.session['active_family_id'] = family.id
                return redirect('main:dashboard')

        elif action == 'join':
            join_form = FamilyJoinForm(request.POST)
            if join_form.is_valid():
                code = join_form.cleaned_data['invite_code'].strip()
                family = Family.objects.filter(invite_code=code).first()
                if family is None:
                    join_error = 'Семья с таким кодом не найдена.'
                else:
                    Membership.objects.get_or_create(
                        user=request.user,
                        family=family,
                        defaults={
                            'role': Membership.Role.MEMBER,
                            'can_add_transactions': False,
                        },
                    )
                    request.session['active_family_id'] = family.id
                    return redirect('main:dashboard')

    return render(
        request,
        'main/family_setup.html',
        {
            'create_form': create_form,
            'join_form': join_form,
            'join_error': join_error,
        },
    )


@login_required
def family_switch(request, family_id):
    membership = get_object_or_404(Membership, user=request.user, family_id=family_id)
    request.session['active_family_id'] = membership.family_id
    return redirect('main:dashboard')


@login_required
@require_POST
def family_leave(request, family_id):
    membership = get_object_or_404(
        Membership.objects.select_related('family'),
        user=request.user,
        family_id=family_id,
    )
    family = membership.family
    was_owner = membership.role == Membership.Role.OWNER or family.created_by_id == request.user.id

    with transaction.atomic():
        membership.delete()

        remaining = list(
            Membership.objects.filter(family=family).select_related('user').order_by('id')
        )

        if not remaining:
            family.delete()
        else:
            next_owner = remaining[0]
            if was_owner:
                next_owner.role = Membership.Role.OWNER
                next_owner.can_add_transactions = True
                next_owner.save(update_fields=['role', 'can_add_transactions'])

            if family.created_by_id == request.user.id:
                family.created_by = next_owner.user
                family.save(update_fields=['created_by'])

    if request.session.get('active_family_id') == family_id:
        request.session.pop('active_family_id', None)

    messages.success(request, f'Вы покинули семью «{family.name}».')
    return redirect('main:dashboard')


@login_required
def transaction_create(request):
    family, _ = _get_active_family(request)
    if family is None:
        return redirect('main:family_setup')

    if not _can_add_transactions(request.user, family):
        messages.error(request, 'Владелец семьи ещё не разрешил вам добавлять операции.')
        return redirect('main:dashboard')

    if request.method == 'POST':
        form = TransactionForm(request.POST)
        if form.is_valid():
            tx = form.save(commit=False)
            tx.family = family
            tx.user = request.user
            tx.save()
            return redirect('main:dashboard')
    else:
        form = TransactionForm()

    return render(
        request,
        'main/transaction_form.html',
        {'form': form, 'family': family},
    )


@login_required
@require_POST
def member_toggle_transactions(request, membership_id):
    family, _ = _get_active_family(request)
    if family is None:
        return redirect('main:family_setup')

    if not _can_manage_family(request.user, family):
        messages.error(request, 'Менять права участников может только владелец или создатель семьи.')
        return redirect('main:dashboard')

    target = get_object_or_404(Membership, pk=membership_id, family=family)
    if target.user_id == family.created_by_id or target.role == Membership.Role.OWNER:
        messages.error(request, 'Владелец и создатель семьи всегда имеют доступ к операциям.')
        return redirect('main:dashboard')

    target.can_add_transactions = not target.can_add_transactions
    update_fields = ['can_add_transactions']
    if hasattr(target, 'updated_at'):
        update_fields.append('updated_at')
    target.save(update_fields=update_fields)

    state = 'разрешено' if target.can_add_transactions else 'запрещено'
    messages.success(request, f'Добавление операций для {target.user.username} {state}.')
    return redirect('main:dashboard')


@login_required
@require_POST
def member_remove(request, membership_id):
    family, _ = _get_active_family(request)
    if family is None:
        return redirect('main:family_setup')

    if not _can_manage_family(request.user, family):
        messages.error(request, 'Удалять участников может только владелец или создатель семьи.')
        return redirect('main:dashboard')

    target = get_object_or_404(Membership, pk=membership_id, family=family)

    if target.user_id == request.user.id:
        messages.error(request, 'Нельзя удалить самого себя из семьи.')
        return redirect('main:dashboard')

    if target.user_id == family.created_by_id:
        messages.error(request, 'Нельзя удалить создателя семьи.')
        return redirect('main:dashboard')

    username = target.user.username
    target.delete()
    messages.success(request, f'Участник {username} удалён из семьи.')
    return redirect('main:dashboard')