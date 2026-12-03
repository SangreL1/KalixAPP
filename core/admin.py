from django.contrib import admin

from .models import MealEntry, UserProfile, WeightLog


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'sex', 'age', 'current_weight_kg', 'goal_weight_kg', 'goal', 'training_days')
    search_fields = ('user__username', 'user__first_name')


@admin.register(MealEntry)
class MealEntryAdmin(admin.ModelAdmin):
    list_display = ('dish_name', 'user', 'date', 'meal_type', 'calories', 'source')
    list_filter = ('meal_type', 'source', 'date')
    search_fields = ('dish_name', 'user__username')


@admin.register(WeightLog)
class WeightLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'weight_kg', 'note')
    list_filter = ('date',)
    search_fields = ('user__username',)
