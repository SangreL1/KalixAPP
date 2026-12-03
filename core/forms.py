from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils import timezone

from .models import MealEntry, UserProfile, WeightLog
from .services.gemini import ALLOWED_IMAGE_TYPES, EXTENSION_MIME_MAP, MAX_IMAGE_BYTES

User = get_user_model()


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(
        label='Nombre',
        max_length=80,
        required=True,
        widget=forms.TextInput(attrs={'placeholder': 'Ej: Camila', 'autocomplete': 'given-name'}),
    )
    username = forms.CharField(
        label='Usuario',
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'Ej: camila_fit', 'autocomplete': 'username'}),
    )

    class Meta:
        model = User
        fields = ('first_name', 'username')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].label = 'Contraseña'
        self.fields['password1'].help_text = 'Mínimo 8 caracteres. Evita claves muy comunes.'
        self.fields['password2'].label = 'Confirmar contraseña'
        self.fields['password2'].help_text = 'Repite la misma contraseña.'


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label='Usuario',
        widget=forms.TextInput(attrs={'placeholder': 'Tu nombre de usuario', 'autocomplete': 'username'}),
    )
    password = forms.CharField(
        label='Contraseña',
        widget=forms.PasswordInput(attrs={'placeholder': 'Tu contraseña', 'autocomplete': 'current-password'}),
    )


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = [
            'sex',
            'age',
            'height_cm',
            'current_weight_kg',
            'goal_weight_kg',
            'goal',
            'activity_level',
            'training_level',
            'equipment',
            'training_days',
        ]
        widgets = {
            'age': forms.NumberInput(attrs={'min': 14, 'max': 100, 'inputmode': 'numeric'}),
            'height_cm': forms.NumberInput(attrs={'min': 120, 'max': 230, 'inputmode': 'numeric'}),
            'current_weight_kg': forms.NumberInput(attrs={'min': 30, 'max': 300, 'step': '0.1', 'inputmode': 'decimal'}),
            'goal_weight_kg': forms.NumberInput(attrs={'min': 30, 'max': 300, 'step': '0.1', 'inputmode': 'decimal'}),
            'training_days': forms.NumberInput(attrs={'min': 2, 'max': 6, 'inputmode': 'numeric'}),
        }


class MealAIForm(forms.Form):
    meal_type = forms.ChoiceField(
        label='Momento del día',
        choices=MealEntry.MEAL_TYPE_CHOICES,
        initial=MealEntry.TYPE_LUNCH,
    )
    description = forms.CharField(
        label='¿Qué comiste?',
        required=False,
        widget=forms.Textarea(
            attrs={
                'rows': 3,
                'placeholder': 'Ej: 1 marraqueta con palta y 2 huevos revueltos, más un té sin azúcar',
            }
        ),
    )
    photo = forms.FileField(
        label='Foto del plato (opcional)',
        required=False,
        widget=forms.ClearableFileInput(
            attrs={
                'accept': 'image/*',
                'capture': 'environment',
            }
        ),
    )

    def clean_photo(self):
        photo = self.cleaned_data.get('photo')
        if not photo:
            return photo
        if photo.size > MAX_IMAGE_BYTES:
            raise forms.ValidationError(
                'La imagen supera el máximo de 5 MB. Elige una foto más liviana.'
            )
        content_type = (getattr(photo, 'content_type', '') or '').lower().strip()
        name = (getattr(photo, 'name', '') or '').lower()
        valid_mime = content_type in ALLOWED_IMAGE_TYPES
        valid_ext = any(name.endswith(ext) for ext in EXTENSION_MIME_MAP)
        if not (valid_mime or valid_ext):
            raise forms.ValidationError(
                'Formato de imagen no compatible. Usa JPG, PNG o WebP.'
            )
        return photo

    def clean(self):
        cleaned = super().clean()
        description = (cleaned.get('description') or '').strip()
        photo = cleaned.get('photo')
        if not description and not photo:
            raise forms.ValidationError(
                'Describe tu plato o sube una foto para que la IA pueda estimar las calorías.'
            )
        return cleaned


class MealManualForm(forms.ModelForm):
    class Meta:
        model = MealEntry
        fields = ['meal_type', 'dish_name', 'calories', 'protein_g', 'carbs_g', 'fat_g', 'description']
        widgets = {
            'dish_name': forms.TextInput(attrs={'placeholder': 'Ej: Cazuela de pollo'}),
            'calories': forms.NumberInput(attrs={'min': 1, 'max': 10000, 'inputmode': 'numeric', 'placeholder': '450'}),
            'protein_g': forms.NumberInput(attrs={'min': 0, 'max': 1000, 'step': '0.1', 'inputmode': 'decimal'}),
            'carbs_g': forms.NumberInput(attrs={'min': 0, 'max': 1000, 'step': '0.1', 'inputmode': 'decimal'}),
            'fat_g': forms.NumberInput(attrs={'min': 0, 'max': 1000, 'step': '0.1', 'inputmode': 'decimal'}),
            'description': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Notas o porción (opcional)'}),
        }


class MealEditForm(forms.ModelForm):
    class Meta:
        model = MealEntry
        fields = ['meal_type', 'dish_name', 'calories', 'protein_g', 'carbs_g', 'fat_g', 'description', 'ai_comment']
        widgets = {
            'calories': forms.NumberInput(attrs={'min': 1, 'max': 10000, 'inputmode': 'numeric'}),
            'protein_g': forms.NumberInput(attrs={'min': 0, 'max': 1000, 'step': '0.1', 'inputmode': 'decimal'}),
            'carbs_g': forms.NumberInput(attrs={'min': 0, 'max': 1000, 'step': '0.1', 'inputmode': 'decimal'}),
            'fat_g': forms.NumberInput(attrs={'min': 0, 'max': 1000, 'step': '0.1', 'inputmode': 'decimal'}),
            'description': forms.Textarea(attrs={'rows': 2}),
            'ai_comment': forms.Textarea(attrs={'rows': 2}),
        }


class WeightLogForm(forms.ModelForm):
    class Meta:
        model = WeightLog
        fields = ['date', 'weight_kg', 'note']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'weight_kg': forms.NumberInput(attrs={'min': 30, 'max': 300, 'step': '0.1', 'inputmode': 'decimal', 'placeholder': '72.5'}),
            'note': forms.TextInput(attrs={'placeholder': 'Ej: En ayunas'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['date'].initial = timezone.localdate()
