from decimal import Decimal
from io import BytesIO
from unittest.mock import MagicMock, patch

import requests
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import MealEntry, UserProfile, WeightLog
from .services.gemini import GeminiAnalysisError, analyze_meal

User = get_user_model()


class UserProfileCalculationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='Password123!')

    def test_bmi_and_categories(self):
        profile = UserProfile.objects.create(
            user=self.user,
            sex=UserProfile.SEX_MALE,
            age=30,
            height_cm=175,
            current_weight_kg=Decimal('70.0'),
            goal_weight_kg=Decimal('68.0'),
            goal=UserProfile.GOAL_MAINTAIN,
            activity_level=UserProfile.ACTIVITY_MODERATE,
            training_level=UserProfile.LEVEL_BEGINNER,
            equipment=UserProfile.EQUIPMENT_DUMBBELLS,
            training_days=3,
        )
        self.assertEqual(profile.bmi, 22.9)
        self.assertEqual(profile.bmi_category, 'normal')

        profile.current_weight_kg = Decimal('52.0')
        self.assertEqual(profile.bmi_category, 'underweight')

        profile.current_weight_kg = Decimal('84.0')
        self.assertEqual(profile.bmi_category, 'overweight')

        profile.current_weight_kg = Decimal('98.0')
        self.assertEqual(profile.bmi_category, 'obesity')

    def test_calorie_targets_and_floors(self):
        # Mujer pequeña y sedentaria: TDEE - 500 bajaría de 1200 -> aplica piso 1200
        female = UserProfile.objects.create(
            user=self.user,
            sex=UserProfile.SEX_FEMALE,
            age=40,
            height_cm=155,
            current_weight_kg=Decimal('52.0'),
            goal_weight_kg=Decimal('50.0'),
            goal=UserProfile.GOAL_LOSE,
            activity_level=UserProfile.ACTIVITY_SEDENTARY,
            training_level=UserProfile.LEVEL_BEGINNER,
            equipment=UserProfile.EQUIPMENT_BODYWEIGHT,
            training_days=3,
        )
        self.assertEqual(female.daily_calorie_target, 1200)
        self.assertEqual(female.daily_protein_target_g, round(1.8 * 52.0))
        self.assertGreater(female.daily_carbs_target_g, 0)
        self.assertGreater(female.daily_fat_target_g, 0)

        # Hombre pequeño y sedentario: aplica piso 1500
        male_user = User.objects.create_user(username='maleuser', password='Password123!')
        male = UserProfile.objects.create(
            user=male_user,
            sex=UserProfile.SEX_MALE,
            age=35,
            height_cm=165,
            current_weight_kg=Decimal('60.0'),
            goal_weight_kg=Decimal('58.0'),
            goal=UserProfile.GOAL_LOSE,
            activity_level=UserProfile.ACTIVITY_SEDENTARY,
            training_level=UserProfile.LEVEL_BEGINNER,
            equipment=UserProfile.EQUIPMENT_BANDS,
            training_days=3,
        )
        self.assertEqual(male.daily_calorie_target, 1500)

        # Ganar músculo suma +300 kcal al TDEE
        male.goal = UserProfile.GOAL_GAIN
        self.assertEqual(male.daily_calorie_target, male.tdee + 300)


class GeminiServiceTests(TestCase):
    @override_settings(GEMINI_API_KEY='')
    def test_missing_api_key_raises_clear_error(self):
        with self.assertRaises(GeminiAnalysisError) as ctx:
            analyze_meal(description='1 marraqueta con palta')
        self.assertIn('GEMINI_API_KEY', str(ctx.exception))

    @override_settings(GEMINI_API_KEY='fake-key', GEMINI_MODEL='gemini-2.5-flash')
    @patch('core.services.gemini.requests.post')
    def test_timeout_raises_controlled_error(self, mock_post):
        mock_post.side_effect = requests.Timeout('timeout')
        with self.assertRaises(GeminiAnalysisError) as ctx:
            analyze_meal(description='Cazuela de pollo')
        self.assertIn('timeout', str(ctx.exception).lower())

    @override_settings(GEMINI_API_KEY='fake-key', GEMINI_MODEL='gemini-2.5-flash')
    @patch('core.services.gemini.requests.post')
    def test_invalid_json_raises_controlled_error(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            'candidates': [{'content': {'parts': [{'text': 'no es json'}]}}]
        }
        mock_post.return_value = mock_resp

        with self.assertRaises(GeminiAnalysisError):
            analyze_meal(description='Empanada')

    @override_settings(GEMINI_API_KEY='fake-key', GEMINI_MODEL='gemini-2.5-flash')
    @patch('core.services.gemini.requests.post')
    def test_successful_analysis_with_image_and_headers(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            'candidates': [{
                'content': {
                    'parts': [{
                        'text': (
                            '{"plato": "Marraqueta con palta", "kcal": 340, '
                            '"proteina_g": 8.5, "carbos_g": 44.0, "grasa_g": 13.0, '
                            '"comentario": "Buena fuente de grasas saludables."}'
                        )
                    }]
                }
            }]
        }
        mock_post.return_value = mock_resp

        fake_img = SimpleUploadedFile('plato.jpg', b'\xff\xd8\xff\xe0test', content_type='image/jpeg')
        result = analyze_meal(description='Marraqueta con palta', image_file=fake_img, meal_type_label='Once')

        self.assertEqual(result['dish_name'], 'Marraqueta con palta')
        self.assertEqual(result['calories'], 340)
        self.assertEqual(result['protein_g'], Decimal('8.5'))

        _, kwargs = mock_post.call_args
        self.assertEqual(kwargs['headers']['x-goog-api-key'], 'fake-key')
        self.assertEqual(kwargs['json']['generationConfig']['responseMimeType'], 'application/json')
        parts = kwargs['json']['contents'][0]['parts']
        self.assertEqual(len(parts), 2)
        self.assertEqual(parts[1]['inline_data']['mime_type'], 'image/jpeg')

    @override_settings(GEMINI_API_KEY='fake-key', GEMINI_MODEL='gemini-2.5-flash')
    @patch('core.services.gemini.requests.post')
    def test_zero_calorie_drink_like_water_is_accepted(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            'candidates': [{
                'content': {
                    'parts': [{
                        'text': (
                            '{"plato": "Vaso de agua", "kcal": 0, '
                            '"proteina_g": 0, "carbos_g": 0, "grasa_g": 0, '
                            '"comentario": "Excelente hidratación sin calorías."}'
                        )
                    }]
                }
            }]
        }
        mock_post.return_value = mock_resp

        result = analyze_meal(description='Un vaso de agua')
        self.assertEqual(result['dish_name'], 'Vaso de agua')
        self.assertEqual(result['calories'], 0)


class AppFlowTests(TestCase):
    def test_full_user_flow_and_isolation(self):
        # 1. Registro
        resp = self.client.post(reverse('core:register'), {
            'first_name': 'Camila',
            'username': 'camila_cl',
            'password1': 'ClaveSegura99!',
            'password2': 'ClaveSegura99!',
        })
        self.assertRedirects(resp, reverse('core:onboarding'))

        # 2. Onboarding
        resp = self.client.post(reverse('core:onboarding'), {
            'sex': 'F',
            'age': 28,
            'height_cm': 162,
            'current_weight_kg': '72.0',
            'goal_weight_kg': '64.0',
            'goal': 'lose',
            'activity_level': 'light',
            'training_level': 'beginner',
            'equipment': 'dumbbells',
            'training_days': 4,
        })
        self.assertRedirects(resp, reverse('core:today'))

        # 3. Hoy vacío
        resp = self.client.get(reverse('core:today'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Camila')
        self.assertContains(resp, 'IMC')

        # 4. Agregar comida manual
        resp = self.client.post(reverse('core:meal_add'), {
            'action': 'manual',
            'meal_type': 'lunch',
            'dish_name': 'Cazuela de vacuno',
            'calories': 480,
            'protein_g': '32.0',
            'carbs_g': '45.0',
            'fat_g': '16.0',
            'description': 'Plato normal',
        })
        self.assertRedirects(resp, reverse('core:today'))

        meal = MealEntry.objects.get(dish_name='Cazuela de vacuno')
        resp = self.client.get(reverse('core:today'))
        self.assertContains(resp, '480 kcal')

        # 5. Agregar comida con IA simulada
        with override_settings(GEMINI_API_KEY='fake-key'):
            with patch('core.views.analyze_meal') as mock_ai:
                mock_ai.return_value = {
                    'dish_name': 'Té con pan con palta',
                    'calories': 310,
                    'protein_g': Decimal('7.0'),
                    'carbs_g': Decimal('38.0'),
                    'fat_g': Decimal('14.0'),
                    'ai_comment': 'Porción chilena típica.',
                }
                resp = self.client.post(reverse('core:meal_add'), {
                    'action': 'ai',
                    'meal_type': 'once',
                    'description': '1 marraqueta con palta y té',
                })
                self.assertRedirects(resp, reverse('core:today'))
                self.assertTrue(MealEntry.objects.filter(dish_name='Té con pan con palta', source='ai').exists())

        # 6. Plan (incluye caminata, guía gráfica, Bajar la panza y rutinas A/B, sin comidas)
        resp = self.client.get(reverse('core:plan'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Caminata diaria')
        self.assertContains(resp, 'Rutina A')
        self.assertContains(resp, 'Rutina B')
        self.assertContains(resp, 'Bajar la panza')
        self.assertContains(resp, '<svg viewBox="0 0 120 90"')
        self.assertNotContains(resp, 'Ideas de comidas para tu objetivo')

        # 6b. Sección Comidas muestra catálogo variado y registro rápido en 1 toque
        resp = self.client.get(reverse('core:meal_add'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Catálogo de comidas')
        self.assertContains(resp, 'Charquicán liviano')

        resp = self.client.post(reverse('core:meal_quick_add', args=['lose-yogur-frutillas']))
        self.assertRedirects(resp, reverse('core:today'))
        self.assertTrue(MealEntry.objects.filter(dish_name__icontains='Yogur griego').exists())

        # 7. Progreso (registrar peso y gráfico 7 días)
        resp = self.client.post(reverse('core:progress'), {
            'date': '2026-12-03',
            'weight_kg': '71.4',
            'note': 'En ayunas',
        })
        self.assertRedirects(resp, reverse('core:progress'))
        self.assertTrue(WeightLog.objects.filter(weight_kg=Decimal('71.4')).exists())

        # 8. Logout solo por POST
        self.assertEqual(self.client.get(reverse('core:logout')).status_code, 405)
        resp = self.client.post(reverse('core:logout'))
        self.assertRedirects(resp, reverse('core:login'))

        # 9. Otro usuario no puede borrar ni editar la comida de Camila
        User.objects.create_user(username='otro', password='Password123!')
        self.client.login(username='otro', password='Password123!')
        self.assertEqual(self.client.get(reverse('core:meal_edit', args=[meal.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('core:meal_delete', args=[meal.pk])).status_code, 404)
        self.assertTrue(MealEntry.objects.filter(pk=meal.pk).exists())
