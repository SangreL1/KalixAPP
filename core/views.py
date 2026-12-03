import math
from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    LoginForm,
    MealAIForm,
    MealEditForm,
    MealManualForm,
    RegisterForm,
    UserProfileForm,
    WeightLogForm,
)
from .models import MealEntry, UserProfile, WeightLog
from .services.fitness_plan import build_fitness_plan
from .services.gemini import GeminiAnalysisError, analyze_meal
from .services.meal_catalog import find_suggested_meal, get_suggested_meals

RING_RADIUS = 84
RING_CIRCUMFERENCE = round(2 * math.pi * RING_RADIUS, 2)


def _get_user_profile(user):
    try:
        return user.profile
    except UserProfile.DoesNotExist:
        return None


def register_view(request):
    if request.user.is_authenticated:
        return redirect('core:today')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, '¡Cuenta creada! Completa tu perfil para calcular tus metas.')
            return redirect('core:onboarding')
    else:
        form = RegisterForm()

    return render(request, 'core/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('core:today')

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect('core:today')
    else:
        form = LoginForm(request)

    return render(request, 'core/login.html', {'form': form})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'Cerraste sesión correctamente.')
    return redirect('core:login')


@login_required
def onboarding_view(request):
    profile = _get_user_profile(request.user)
    is_new = profile is None

    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=profile)
        if form.is_valid():
            saved_profile = form.save(commit=False)
            saved_profile.user = request.user
            saved_profile.save()

            if is_new:
                WeightLog.objects.update_or_create(
                    user=request.user,
                    date=timezone.localdate(),
                    defaults={
                        'weight_kg': saved_profile.current_weight_kg,
                        'note': 'Peso inicial',
                    },
                )
                messages.success(request, '¡Perfil listo! Ya calculamos tus calorías y tu rutina.')
            else:
                messages.success(request, 'Perfil actualizado y metas recalculadas.')
            return redirect('core:today')
    else:
        form = UserProfileForm(instance=profile)

    return render(
        request,
        'core/onboarding.html',
        {
            'form': form,
            'is_new': is_new,
            'profile': profile,
        },
    )


@login_required
def today_view(request):
    profile = _get_user_profile(request.user)
    if profile is None:
        return redirect('core:onboarding')

    today = timezone.localdate()
    meals = MealEntry.objects.filter(user=request.user, date=today)
    totals = meals.aggregate(
        kcal=Sum('calories'),
        protein=Sum('protein_g'),
        carbs=Sum('carbs_g'),
        fat=Sum('fat_g'),
    )

    calories_consumed = int(totals['kcal'] or 0)
    protein_total = float(totals['protein'] or Decimal('0.0'))
    carbs_total = float(totals['carbs'] or Decimal('0.0'))
    fat_total = float(totals['fat'] or Decimal('0.0'))

    calorie_target = profile.daily_calorie_target
    is_over_budget = calories_consumed > calorie_target
    calories_remaining = max(0, calorie_target - calories_consumed)
    calories_over_by = max(0, calories_consumed - calorie_target)

    ratio = min(1.0, calories_consumed / calorie_target) if calorie_target > 0 else 0.0
    ring_offset = round(RING_CIRCUMFERENCE * (1.0 - ratio), 2)

    protein_target = profile.daily_protein_target_g
    protein_pct = min(100, round((protein_total / protein_target) * 100)) if protein_target > 0 else 0
    carbs_target = profile.daily_carbs_target_g
    carbs_pct = min(100, round((carbs_total / carbs_target) * 100)) if carbs_target > 0 else 0
    fat_target = profile.daily_fat_target_g
    fat_pct = min(100, round((fat_total / fat_target) * 100)) if fat_target > 0 else 0
    quick_meals = get_suggested_meals(profile.goal)[:4]

    context = {
        'profile': profile,
        'today': today,
        'meals': meals,
        'calories_consumed': calories_consumed,
        'calorie_target': calorie_target,
        'calories_remaining': calories_remaining,
        'calories_over_by': calories_over_by,
        'is_over_budget': is_over_budget,
        'ring_radius': RING_RADIUS,
        'ring_circumference': RING_CIRCUMFERENCE,
        'ring_offset': ring_offset,
        'protein_total': round(protein_total, 1),
        'protein_target': protein_target,
        'protein_pct': protein_pct,
        'carbs_total': round(carbs_total, 1),
        'carbs_target': carbs_target,
        'carbs_pct': carbs_pct,
        'fat_total': round(fat_total, 1),
        'fat_target': fat_target,
        'fat_pct': fat_pct,
        'quick_meals': quick_meals,
        'active_tab': 'today',
    }
    return render(request, 'core/today.html', context)


@login_required
def meal_add_view(request):
    profile = _get_user_profile(request.user)
    if profile is None:
        return redirect('core:onboarding')

    ai_form = MealAIForm()
    manual_form = MealManualForm()
    active_mode = 'ai'

    if request.method == 'POST':
        action = request.POST.get('action', 'ai')
        if action == 'manual':
            active_mode = 'manual'
            manual_form = MealManualForm(request.POST)
            if manual_form.is_valid():
                meal = manual_form.save(commit=False)
                meal.user = request.user
                meal.date = timezone.localdate()
                meal.source = MealEntry.SOURCE_MANUAL
                meal.save()
                messages.success(request, f'Comida "{meal.dish_name}" guardada.')
                return redirect('core:today')
        else:
            active_mode = 'ai'
            ai_form = MealAIForm(request.POST, request.FILES)
            if ai_form.is_valid():
                meal_type = ai_form.cleaned_data['meal_type']
                meal_type_label = dict(MealEntry.MEAL_TYPE_CHOICES).get(meal_type, '')
                description = ai_form.cleaned_data.get('description', '')
                photo = ai_form.cleaned_data.get('photo')
                try:
                    result = analyze_meal(
                        description=description,
                        image_file=photo,
                        meal_type_label=meal_type_label,
                    )
                except GeminiAnalysisError as exc:
                    ai_form.add_error(None, str(exc))
                else:
                    meal = MealEntry.objects.create(
                        user=request.user,
                        date=timezone.localdate(),
                        meal_type=meal_type,
                        dish_name=result['dish_name'],
                        description=description,
                        calories=result['calories'],
                        protein_g=result['protein_g'],
                        carbs_g=result['carbs_g'],
                        fat_g=result['fat_g'],
                        ai_comment=result['ai_comment'],
                        source=MealEntry.SOURCE_AI,
                    )
                    messages.success(
                        request,
                        f'¡Listo! Estimamos "{meal.dish_name}" en {meal.calories} kcal. Puedes editarlo si quieres ajustar algo.',
                    )
                    return redirect('core:today')

    return render(
        request,
        'core/meal_add.html',
        {
            'profile': profile,
            'ai_form': ai_form,
            'manual_form': manual_form,
            'suggested_meals': get_suggested_meals(profile.goal),
            'active_mode': active_mode,
            'active_tab': 'meal',
        },
    )


@login_required
@require_POST
def meal_quick_add_view(request, slug: str):
    profile = _get_user_profile(request.user)
    if profile is None:
        return redirect('core:onboarding')

    item = find_suggested_meal(slug)
    if item is None:
        messages.error(request, 'No encontramos esa comida sugerida.')
        return redirect('core:meal_add')

    meal = MealEntry.objects.create(
        user=request.user,
        date=timezone.localdate(),
        meal_type=item['meal_type'],
        dish_name=item['dish_name'],
        calories=item['calories'],
        protein_g=item['protein_g'],
        carbs_g=item['carbs_g'],
        fat_g=item['fat_g'],
        ai_comment=item['comment'],
        source=MealEntry.SOURCE_MANUAL,
    )
    messages.success(request, f'Agregaste "{meal.dish_name}" ({meal.calories} kcal) a tu día.')
    return redirect('core:today')


@login_required
def meal_edit_view(request, pk: int):
    meal = get_object_or_404(MealEntry, pk=pk, user=request.user)
    if request.method == 'POST':
        form = MealEditForm(request.POST, instance=meal)
        if form.is_valid():
            form.save()
            messages.success(request, 'Comida actualizada.')
            return redirect('core:today')
    else:
        form = MealEditForm(instance=meal)

    return render(
        request,
        'core/meal_edit.html',
        {
            'form': form,
            'meal': meal,
            'active_tab': 'today',
        },
    )


@login_required
@require_POST
def meal_delete_view(request, pk: int):
    meal = get_object_or_404(MealEntry, pk=pk, user=request.user)
    dish = meal.dish_name
    meal.delete()
    messages.info(request, f'Se eliminó "{dish}".')
    return redirect('core:today')


@login_required
def plan_view(request):
    profile = _get_user_profile(request.user)
    if profile is None:
        return redirect('core:onboarding')

    plan = build_fitness_plan(profile)
    return render(
        request,
        'core/plan.html',
        {
            'profile': profile,
            'plan': plan,
            'suggested_meals': get_suggested_meals(profile.goal),
            'active_tab': 'plan',
        },
    )


@login_required
def progress_view(request):
    profile = _get_user_profile(request.user)
    if profile is None:
        return redirect('core:onboarding')

    if request.method == 'POST':
        form = WeightLogForm(request.POST)
        if form.is_valid():
            log_date = form.cleaned_data['date']
            weight_kg = form.cleaned_data['weight_kg']
            note = form.cleaned_data['note']
            WeightLog.objects.update_or_create(
                user=request.user,
                date=log_date,
                defaults={'weight_kg': weight_kg, 'note': note},
            )
            latest_log = WeightLog.objects.filter(user=request.user).order_by('-date').first()
            if latest_log and latest_log.date == log_date:
                profile.current_weight_kg = weight_kg
                profile.save(update_fields=['current_weight_kg', 'updated_at'])
            messages.success(request, f'Peso registrado: {weight_kg} kg.')
            return redirect('core:progress')
    else:
        form = WeightLogForm()

    logs = list(WeightLog.objects.filter(user=request.user).order_by('-date', '-created_at'))
    if logs:
        latest_weight = float(logs[0].weight_kg)
        start_weight = float(logs[-1].weight_kg)
    else:
        latest_weight = float(profile.current_weight_kg)
        start_weight = float(profile.current_weight_kg)

    weight_change = round(latest_weight - start_weight, 1)
    goal_weight = float(profile.goal_weight_kg)
    kg_diff = round(latest_weight - goal_weight, 1)
    kg_remaining = round(abs(kg_diff), 1)

    today = timezone.localdate()
    start_day = today - timedelta(days=6)
    day_totals_qs = (
        MealEntry.objects.filter(user=request.user, date__range=(start_day, today))
        .values('date')
        .annotate(total_kcal=Sum('calories'))
    )
    day_totals_map = {row['date']: int(row['total_kcal'] or 0) for row in day_totals_qs}

    calorie_target = profile.daily_calorie_target
    max_kcal = max([calorie_target] + list(day_totals_map.values()) + [1])

    weekday_names = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom']
    weekly_bars = []
    for offset in range(6, -1, -1):
        d = today - timedelta(days=offset)
        kcal = day_totals_map.get(d, 0)
        height_pct = round((kcal / max_kcal) * 100) if kcal > 0 else 4
        weekly_bars.append({
            'date': d,
            'label': weekday_names[d.weekday()],
            'kcal': kcal,
            'height_pct': max(4, height_pct),
            'is_over': kcal > calorie_target,
            'is_today': d == today,
        })

    target_line_pct = round((calorie_target / max_kcal) * 100)

    return render(
        request,
        'core/progress.html',
        {
            'profile': profile,
            'form': form,
            'logs': logs,
            'latest_weight': latest_weight,
            'start_weight': start_weight,
            'weight_change': weight_change,
            'kg_diff': kg_diff,
            'kg_remaining': kg_remaining,
            'weekly_bars': weekly_bars,
            'calorie_target': calorie_target,
            'target_line_pct': target_line_pct,
            'active_tab': 'progress',
        },
    )
