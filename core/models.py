from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class UserProfile(models.Model):
    """Perfil físico y objetivos de cada usuario para calcular metas y rutinas."""

    SEX_MALE = 'M'
    SEX_FEMALE = 'F'
    SEX_CHOICES = [
        (SEX_MALE, 'Hombre'),
        (SEX_FEMALE, 'Mujer'),
    ]

    GOAL_LOSE = 'lose'
    GOAL_MAINTAIN = 'maintain'
    GOAL_GAIN = 'gain'
    GOAL_CHOICES = [
        (GOAL_LOSE, 'Bajar de peso'),
        (GOAL_MAINTAIN, 'Mantener peso'),
        (GOAL_GAIN, 'Ganar músculo'),
    ]

    ACTIVITY_SEDENTARY = 'sedentary'
    ACTIVITY_LIGHT = 'light'
    ACTIVITY_MODERATE = 'moderate'
    ACTIVITY_ACTIVE = 'active'
    ACTIVITY_VERY_ACTIVE = 'very_active'
    ACTIVITY_CHOICES = [
        (ACTIVITY_SEDENTARY, 'Sedentario (poco o nada de ejercicio)'),
        (ACTIVITY_LIGHT, 'Ligero (1 a 3 días por semana)'),
        (ACTIVITY_MODERATE, 'Moderado (3 a 5 días por semana)'),
        (ACTIVITY_ACTIVE, 'Activo (6 a 7 días por semana)'),
        (ACTIVITY_VERY_ACTIVE, 'Muy activo (entrenamiento intenso o trabajo físico)'),
    ]
    ACTIVITY_MULTIPLIERS = {
        ACTIVITY_SEDENTARY: 1.2,
        ACTIVITY_LIGHT: 1.375,
        ACTIVITY_MODERATE: 1.55,
        ACTIVITY_ACTIVE: 1.725,
        ACTIVITY_VERY_ACTIVE: 1.9,
    }

    LEVEL_BEGINNER = 'beginner'
    LEVEL_INTERMEDIATE = 'intermediate'
    TRAINING_LEVEL_CHOICES = [
        (LEVEL_BEGINNER, 'Principiante'),
        (LEVEL_INTERMEDIATE, 'Intermedio'),
    ]

    EQUIPMENT_DUMBBELLS = 'dumbbells'
    EQUIPMENT_BANDS = 'bands'
    EQUIPMENT_BODYWEIGHT = 'bodyweight'
    EQUIPMENT_CHOICES = [
        (EQUIPMENT_DUMBBELLS, 'Mancuernas'),
        (EQUIPMENT_BANDS, 'Bandas elásticas'),
        (EQUIPMENT_BODYWEIGHT, 'Solo peso corporal'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    sex = models.CharField('Sexo', max_length=1, choices=SEX_CHOICES)
    age = models.PositiveSmallIntegerField(
        'Edad',
        validators=[MinValueValidator(14), MaxValueValidator(100)],
    )
    height_cm = models.PositiveSmallIntegerField(
        'Estatura (cm)',
        validators=[MinValueValidator(120), MaxValueValidator(230)],
    )
    current_weight_kg = models.DecimalField(
        'Peso actual (kg)',
        max_digits=5,
        decimal_places=1,
        validators=[MinValueValidator(Decimal('30.0')), MaxValueValidator(Decimal('300.0'))],
    )
    goal_weight_kg = models.DecimalField(
        'Peso meta (kg)',
        max_digits=5,
        decimal_places=1,
        validators=[MinValueValidator(Decimal('30.0')), MaxValueValidator(Decimal('300.0'))],
    )
    goal = models.CharField('Objetivo', max_length=16, choices=GOAL_CHOICES)
    activity_level = models.CharField(
        'Nivel de actividad',
        max_length=16,
        choices=ACTIVITY_CHOICES,
    )
    training_level = models.CharField(
        'Nivel de entrenamiento',
        max_length=16,
        choices=TRAINING_LEVEL_CHOICES,
    )
    equipment = models.CharField(
        'Equipo en casa',
        max_length=16,
        choices=EQUIPMENT_CHOICES,
    )
    training_days = models.PositiveSmallIntegerField(
        'Días de entrenamiento por semana',
        validators=[MinValueValidator(2), MaxValueValidator(6)],
        default=3,
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Perfil de usuario'
        verbose_name_plural = 'Perfiles de usuario'

    def __str__(self) -> str:
        return f'Perfil de {self.user.username}'

    @property
    def bmi(self) -> float:
        """Índice de Masa Corporal redondeado a 1 decimal."""
        height_m = self.height_cm / 100.0
        return round(float(self.current_weight_kg) / (height_m ** 2), 1)

    @property
    def bmi_category(self) -> str:
        """Código de categoría de IMC."""
        bmi_val = self.bmi
        if bmi_val < 18.5:
            return 'underweight'
        if bmi_val < 25.0:
            return 'normal'
        if bmi_val < 30.0:
            return 'overweight'
        return 'obesity'

    @property
    def bmi_category_label(self) -> str:
        """Etiqueta legible de categoría de IMC en español de Chile."""
        labels = {
            'underweight': 'Bajo peso',
            'normal': 'Peso normal',
            'overweight': 'Sobrepeso',
            'obesity': 'Obesidad',
        }
        return labels[self.bmi_category]

    @property
    def bmr(self) -> float:
        """Tasa metabólica basal usando la ecuación de Mifflin-St Jeor."""
        weight = float(self.current_weight_kg)
        sex_offset = 5 if self.sex == self.SEX_MALE else -161
        return (10.0 * weight) + (6.25 * self.height_cm) - (5.0 * self.age) + sex_offset

    @property
    def tdee(self) -> int:
        """Gasto calórico diario estimado (kcal/día)."""
        multiplier = self.ACTIVITY_MULTIPLIERS.get(self.activity_level, 1.2)
        return round(self.bmr * multiplier)

    @property
    def daily_calorie_floor(self) -> int:
        """Piso calórico mínimo seguro según sexo."""
        return 1500 if self.sex == self.SEX_MALE else 1200

    @property
    def daily_calorie_target(self) -> int:
        """Meta diaria de calorías según objetivo y piso mínimo."""
        tdee_val = self.tdee
        if self.goal == self.GOAL_LOSE:
            return max(self.daily_calorie_floor, tdee_val - 500)
        if self.goal == self.GOAL_GAIN:
            return tdee_val + 300
        return tdee_val

    @property
    def daily_protein_target_g(self) -> int:
        """Meta diaria de proteína: 1,8 g por kg de peso actual."""
        return round(1.8 * float(self.current_weight_kg))

    @property
    def daily_fat_target_g(self) -> int:
        """Meta diaria de grasas saludables (~25% de las calorías objetivo)."""
        return max(35, round((self.daily_calorie_target * 0.25) / 9.0))

    @property
    def daily_carbs_target_g(self) -> int:
        """Meta diaria de carbohidratos con las calorías restantes."""
        remaining_kcal = self.daily_calorie_target - (self.daily_protein_target_g * 4) - (self.daily_fat_target_g * 9)
        return max(50, round(remaining_kcal / 4.0))

    @property
    def is_underweight_losing(self) -> bool:
        """Indica si el usuario tiene IMC bajo y marcó bajar de peso."""
        return self.bmi_category == 'underweight' and self.goal == self.GOAL_LOSE


class MealEntry(models.Model):
    """Registro de comida diaria con calorías y macronutrientes."""

    TYPE_BREAKFAST = 'breakfast'
    TYPE_LUNCH = 'lunch'
    TYPE_ONCE = 'once'
    TYPE_DINNER = 'dinner'
    TYPE_SNACK = 'snack'
    MEAL_TYPE_CHOICES = [
        (TYPE_BREAKFAST, 'Desayuno'),
        (TYPE_LUNCH, 'Almuerzo'),
        (TYPE_ONCE, 'Once'),
        (TYPE_DINNER, 'Cena'),
        (TYPE_SNACK, 'Snack'),
    ]

    SOURCE_AI = 'ai'
    SOURCE_MANUAL = 'manual'
    SOURCE_CHOICES = [
        (SOURCE_AI, 'Estimación IA'),
        (SOURCE_MANUAL, 'Ingreso manual'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='meals',
    )
    date = models.DateField('Fecha', default=timezone.localdate)
    meal_type = models.CharField('Momento del día', max_length=16, choices=MEAL_TYPE_CHOICES)
    dish_name = models.CharField('Plato', max_length=160)
    description = models.TextField('Descripción', blank=True)
    calories = models.PositiveIntegerField(
        'Calorías (kcal)',
        validators=[MinValueValidator(1), MaxValueValidator(10000)],
    )
    protein_g = models.DecimalField(
        'Proteína (g)',
        max_digits=6,
        decimal_places=1,
        default=Decimal('0.0'),
        validators=[MinValueValidator(Decimal('0.0')), MaxValueValidator(Decimal('1000.0'))],
    )
    carbs_g = models.DecimalField(
        'Carbohidratos (g)',
        max_digits=6,
        decimal_places=1,
        default=Decimal('0.0'),
        validators=[MinValueValidator(Decimal('0.0')), MaxValueValidator(Decimal('1000.0'))],
    )
    fat_g = models.DecimalField(
        'Grasas (g)',
        max_digits=6,
        decimal_places=1,
        default=Decimal('0.0'),
        validators=[MinValueValidator(Decimal('0.0')), MaxValueValidator(Decimal('1000.0'))],
    )
    ai_comment = models.TextField('Comentario nutricional', blank=True)
    source = models.CharField('Origen', max_length=10, choices=SOURCE_CHOICES, default=SOURCE_MANUAL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Comida'
        verbose_name_plural = 'Comidas'
        ordering = ['-date', '-created_at']

    def __str__(self) -> str:
        return f'{self.dish_name} ({self.calories} kcal)'


class WeightLog(models.Model):
    """Registro histórico de peso corporal por fecha."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='weight_logs',
    )
    date = models.DateField('Fecha', default=timezone.localdate)
    weight_kg = models.DecimalField(
        'Peso (kg)',
        max_digits=5,
        decimal_places=1,
        validators=[MinValueValidator(Decimal('30.0')), MaxValueValidator(Decimal('300.0'))],
    )
    note = models.CharField('Nota', max_length=140, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Registro de peso'
        verbose_name_plural = 'Registros de peso'
        ordering = ['-date', '-created_at']
        unique_together = ('user', 'date')

    def __str__(self) -> str:
        return f'{self.date}: {self.weight_kg} kg'
