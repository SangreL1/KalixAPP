import base64
import json
from decimal import Decimal, InvalidOperation

import requests
from django.conf import settings

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_TYPES = {
    'image/jpeg': 'image/jpeg',
    'image/jpg': 'image/jpeg',
    'image/png': 'image/png',
    'image/webp': 'image/webp',
}
EXTENSION_MIME_MAP = {
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.png': 'image/png',
    '.webp': 'image/webp',
}


class GeminiAnalysisError(Exception):
    """Error controlado y legible para el usuario al consultar la API de Gemini."""


def _resolve_mime_type(image_file) -> str:
    content_type = (getattr(image_file, 'content_type', '') or '').lower().strip()
    if content_type in ALLOWED_IMAGE_TYPES:
        return ALLOWED_IMAGE_TYPES[content_type]

    name = (getattr(image_file, 'name', '') or '').lower()
    for ext, mime in EXTENSION_MIME_MAP.items():
        if name.endswith(ext):
            return mime

    raise GeminiAnalysisError(
        'Formato de imagen no compatible. Usa una foto JPG, PNG o WebP.'
    )


def _to_non_negative_int(value, default: int = 0) -> int:
    try:
        parsed = int(round(float(value)))
    except (TypeError, ValueError):
        return default
    return max(0, parsed)


def _to_non_negative_decimal(value) -> Decimal:
    try:
        parsed = Decimal(str(round(float(value), 1)))
    except (TypeError, ValueError, InvalidOperation):
        return Decimal('0.0')
    return max(Decimal('0.0'), parsed)


def analyze_meal(description: str = '', image_file=None, meal_type_label: str = '') -> dict:
    """
    Envía la descripción y/o foto de una comida a Gemini (generateContent)
    y retorna un diccionario normalizado con plato, kcal, macros y comentario.
    """
    api_key = getattr(settings, 'GEMINI_API_KEY', '').strip()
    if not api_key:
        raise GeminiAnalysisError(
            'No hay una clave GEMINI_API_KEY configurada en .env. '
            'Puedes registrar tus calorías manualmente sin problema.'
        )

    clean_description = (description or '').strip()
    if not clean_description and image_file is None:
        raise GeminiAnalysisError(
            'Describe lo que comiste o sube una foto del plato para analizarlo.'
        )

    parts = []
    prompt_context = (
        'Eres un nutricionista experto en alimentación chilena. Analiza la imagen y/o descripción '
        'para estimar con precisión calorías y macronutrientes.\n'
        'Reglas clave:\n'
        '1. Si ves agua, té sin azúcar, café solo, mate sin azúcar o bebida zero/light, '
        'es un alimento válido con 0 kcal (proteina_g: 0, carbos_g: 0, grasa_g: 0).\n'
        '2. Si no se indica cantidad exacta, usa porciones estándar chilenas: '
        '1 marraqueta entera = 2 mitades (~100 g, ~270 kcal), 1 hallulla (~90 g, ~260 kcal), '
        '1 cucharada de palta (~30 g, ~50 kcal), 1 plato hondo de cazuela (~380-450 kcal), '
        '1 empanada de horno mediana (~450-550 kcal), 1 completo italiano (~550-650 kcal).\n'
        '3. Evalúa el tamaño del plato, aceites visibles, salsas, queso o acompañamientos en la foto.\n'
        '4. Responde EXCLUSIVAMENTE un objeto JSON válido con estas claves exactas: '
        '{"plato": string, "kcal": integer, "proteina_g": number, '
        '"carbos_g": number, "grasa_g": number, "comentario": string}.\n'
        '5. En "comentario" da una observación práctica y amigable en español de Chile (máx. 2 frases).'
    )
    if meal_type_label:
        prompt_context += f' Momento del día: {meal_type_label}.'
    if clean_description:
        prompt_context += f' Descripción del usuario: {clean_description}'

    parts.append({'text': prompt_context})

    if image_file is not None:
        if getattr(image_file, 'size', 0) > MAX_IMAGE_BYTES:
            raise GeminiAnalysisError(
                'La foto supera los 5 MB permitidos. Sube una imagen más liviana o describe el plato.'
            )
        mime_type = _resolve_mime_type(image_file)
        image_file.seek(0)
        raw_bytes = image_file.read()
        if not raw_bytes:
            raise GeminiAnalysisError('El archivo de imagen está vacío.')
        encoded = base64.b64encode(raw_bytes).decode('ascii')
        parts.append({
            'inline_data': {
                'mime_type': mime_type,
                'data': encoded,
            }
        })

    model = (getattr(settings, 'GEMINI_MODEL', 'gemini-flash-lite-latest') or 'gemini-flash-lite-latest').strip()
    if model.startswith('models/'):
        model = model[len('models/'):]

    headers = {
        'Content-Type': 'application/json',
        'x-goog-api-key': api_key,
    }
    payload = {
        'contents': [{'parts': parts}],
        'generationConfig': {
            'responseMimeType': 'application/json',
            'temperature': 0.2,
            'maxOutputTokens': 250,
        },
    }

    models_to_try = [model]
    for fallback in (
        'gemini-flash-lite-latest',
        'gemini-flash-latest',
        'gemini-3.1-flash-lite-preview',
        'gemini-3-flash-preview',
    ):
        if fallback not in models_to_try:
            models_to_try.append(fallback)

    response = None
    last_timeout = None
    for candidate_model in models_to_try:
        url = f'https://generativelanguage.googleapis.com/v1beta/models/{candidate_model}:generateContent'
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=25)
        except requests.Timeout as exc:
            last_timeout = exc
            continue
        except requests.RequestException as exc:
            raise GeminiAnalysisError(
                'No pudimos conectarnos con Gemini por un error de red. Revisa tu conexión o ingresa los datos manualmente.'
            ) from exc

        if response.status_code not in (404, 500, 502, 503, 504):
            break

    if response is None:
        raise GeminiAnalysisError(
            'La consulta a Gemini tardó demasiado (timeout). Intenta de nuevo o usa el ingreso manual.'
        ) from last_timeout

    if response.status_code in (401, 403):
        raise GeminiAnalysisError(
            'La clave GEMINI_API_KEY fue rechazada o no tiene permisos. Revísala en tu archivo .env.'
        )
    if response.status_code == 429:
        raise GeminiAnalysisError(
            'Se alcanzó el límite temporal de consultas gratuitas de Gemini. Espera un momento o usa el ingreso manual.'
        )
    if response.status_code in (502, 503, 504):
        raise GeminiAnalysisError(
            'El servicio de Gemini está temporalmente saturado (503). Intenta de nuevo en unos segundos o usa el ingreso manual.'
        )
    if response.status_code >= 400:
        raise GeminiAnalysisError(
            f'Gemini respondió con un error ({response.status_code}). Intenta nuevamente o usa el ingreso manual.'
        )

    try:
        data = response.json()
        raw_text = data['candidates'][0]['content']['parts'][0]['text']
        parsed = json.loads(raw_text)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise GeminiAnalysisError(
            'Gemini devolvió una respuesta inesperada que no se pudo leer. Prueba describiendo mejor el plato o usa el ingreso manual.'
        ) from exc

    if not isinstance(parsed, dict):
        raise GeminiAnalysisError(
            'El formato de respuesta de Gemini no es válido. Usa el ingreso manual.'
        )

    dish_name = str(parsed.get('plato') or clean_description or 'Comida estimada').strip()[:160]
    raw_kcal = parsed.get('kcal')
    if raw_kcal is None:
        raise GeminiAnalysisError(
            'No se pudieron estimar las calorías del plato. Agrega más detalle o ingrésalas manualmente.'
        )
    calories = _to_non_negative_int(raw_kcal, default=-1)
    if calories < 0:
        raise GeminiAnalysisError(
            'No se pudieron estimar las calorías del plato. Agrega más detalle o ingrésalas manualmente.'
        )

    return {
        'dish_name': dish_name,
        'calories': calories,
        'protein_g': _to_non_negative_decimal(parsed.get('proteina_g')),
        'carbs_g': _to_non_negative_decimal(parsed.get('carbos_g')),
        'fat_g': _to_non_negative_decimal(parsed.get('grasa_g')),
        'ai_comment': str(parsed.get('comentario') or '').strip(),
    }
