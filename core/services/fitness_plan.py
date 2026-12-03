from core.models import UserProfile


def _get_bmi_and_goal_tips(profile: UserProfile) -> list[str]:
    """Genera consejos prácticos en español de Chile según IMC y objetivo."""
    tips = []
    cat = profile.bmi_category
    goal = profile.goal

    if cat == 'underweight':
        tips.append(
            'Tu IMC está en rango de bajo peso. Prioriza comidas densas en nutrientes como palta, huevos, legumbres, avena y frutos secos.'
        )
        tips.append(
            f'Apunta a cumplir tus {profile.daily_protein_target_g} g de proteína diarios junto con entrenamiento de fuerza para construir masa muscular.'
        )
    elif cat == 'normal':
        tips.append(
            'Tu IMC está en rango normal. El foco está en mejorar tu composición corporal: mantener músculo y cuidar la calidad de tus comidas.'
        )
        tips.append(
            'Arma tus platos con la regla simple: mitad verduras, un cuarto proteína magra y un cuarto carbohidratos como arroz, papa o legumbres.'
        )
    elif cat == 'overweight':
        tips.append(
            'Tu IMC indica sobrepeso. Un déficit moderado y constante funciona mucho mejor que dietas extremas que terminan en rebote.'
        )
        tips.append(
            'En la once, reemplaza parte del pan o cecinas por huevo revuelto, quesillo, palta medida o yogur natural alto en proteína.'
        )
    else:  # obesity
        tips.append(
            'Tu IMC está en rango de obesidad. Prioriza cambios sostenibles: sumar verduras en almuerzo y cena, tomar más agua y evitar calorías líquidas.'
        )
        tips.append(
            'Cuidar tus gramos diarios de proteína ayuda a mantener la saciedad y proteger tu masa muscular mientras bajas grasa.'
        )

    if goal == UserProfile.GOAL_LOSE:
        tips.append(
            'Evita saltarte comidas para "ahorrar" calorías; suele aumentar la ansiedad en la tarde-noche. Distribuye tu proteína en 3 a 4 comidas.'
        )
    elif goal == UserProfile.GOAL_GAIN:
        tips.append(
            'Para ganar músculo necesitas un superávit moderado (+300 kcal) y descansar al menos 7 horas para que el cuerpo se recupere.'
        )
    else:
        tips.append(
            'Para mantener tu peso de forma estable, pésate 1 o 2 veces por semana en ayunas y ajusta porciones si ves tendencia sostenida.'
        )

    return tips


def _get_walking_plan(profile: UserProfile) -> dict | None:
    """Plan de caminata adicional cuando el objetivo es bajar de peso."""
    if profile.goal != UserProfile.GOAL_LOSE:
        return None

    if profile.bmi_category in ('overweight', 'obesity'):
        target_minutes = '30 a 40 minutos al día (o 7.500 a 9.000 pasos)'
    else:
        target_minutes = '25 a 35 minutos al día (o 8.000 a 10.000 pasos)'

    return {
        'title': 'Caminata diaria para acelerar la pérdida de grasa',
        'target': target_minutes,
        'details': (
            'Camina a paso firme pero que te permita conversar. Puedes dividirlo en dos bloques de 15 minutos, '
            'bajar 2 paraderos antes en el trayecto o salir a caminar después de almuerzo.'
        ),
    }


def _get_routines(equipment: str, level: str) -> tuple[list[dict], list[dict]]:
    """Retorna (rutina_a, rutina_b) adaptadas al equipo en casa y nivel."""
    is_inter = level == UserProfile.LEVEL_INTERMEDIATE
    sets_main = 4 if is_inter else 3
    sets_acc = 3 if is_inter else 2

    if equipment == UserProfile.EQUIPMENT_DUMBBELLS:
        routine_a = [
            {
                'name': 'Sentadilla copa (Goblet squat) con mancuerna',
                'sets': sets_main,
                'reps': '10-12' if is_inter else '10',
                'rest': '90 seg',
                'note': 'Espalda neutra, baja controlado y empuja con toda la planta del pie.',
            },
            {
                'name': 'Press de pecho en el suelo con mancuernas',
                'sets': sets_main,
                'reps': '8-12',
                'rest': '90 seg',
                'note': 'Codos a 45° del torso, apoya la zona lumbar y controla la bajada.',
            },
            {
                'name': 'Remo a un brazo apoyado en silla o cama',
                'sets': sets_main,
                'reps': '10-12 por lado',
                'rest': '75 seg',
                'note': 'Lleva la mancuerna hacia la cadera apretando la espalda.',
            },
            {
                'name': 'Press militar de pie con mancuernas',
                'sets': sets_acc,
                'reps': '8-10',
                'rest': '75 seg',
                'note': 'Aprieta abdomen y glúteos para no arquear la espalda baja.',
            },
            {
                'name': 'Plancha abdominal',
                'sets': sets_acc,
                'reps': '35-45 seg' if is_inter else '25-35 seg',
                'rest': '60 seg',
                'note': 'Empuja el suelo con los antebrazos sin dejar caer la cadera.',
            },
        ]
        routine_b = [
            {
                'name': 'Peso muerto rumano con mancuernas',
                'sets': sets_main,
                'reps': '10-12',
                'rest': '90 seg',
                'note': 'Lleva la cadera hacia atrás con rodillas levemente flexionadas.',
            },
            {
                'name': 'Zancadas (estocadas) alternadas con mancuernas',
                'sets': sets_main,
                'reps': '8-10 por pierna',
                'rest': '90 seg',
                'note': 'Paso firme, torso erguido y rodilla trasera hacia el suelo.',
            },
            {
                'name': 'Flexiones de brazos (en suelo o inclinadas)',
                'sets': sets_main,
                'reps': 'Al fallo técnico (-2 reps)',
                'rest': '75 seg',
                'note': 'Si aún cuesta en el suelo, apoya las manos en una mesa firme.',
            },
            {
                'name': 'Curl de bíceps + extensión de tríceps sobre cabeza',
                'sets': sets_acc,
                'reps': '12 de cada uno',
                'rest': '60 seg',
                'note': 'Movimiento limpio sin balancear el tronco.',
            },
            {
                'name': 'Puente de glúteo con mancuerna sobre la cadera',
                'sets': sets_acc,
                'reps': '12-15',
                'rest': '60 seg',
                'note': 'Sostén 1 segundo arriba apretando glúteos.',
            },
        ]
    elif equipment == UserProfile.EQUIPMENT_BANDS:
        routine_a = [
            {
                'name': 'Sentadilla pisando la banda elástica',
                'sets': sets_main,
                'reps': '12-15',
                'rest': '75 seg',
                'note': 'Banda bajo los pies y sobre los hombros; controla la subida.',
            },
            {
                'name': 'Remo sentado con banda enganchada en los pies',
                'sets': sets_main,
                'reps': '12-15',
                'rest': '75 seg',
                'note': 'Pecho abierto, junta escápulas al tirar hacia el abdomen.',
            },
            {
                'name': 'Press de pecho con banda por detrás de la espalda',
                'sets': sets_main,
                'reps': '12-15',
                'rest': '75 seg',
                'note': 'Empuja al frente y controla el regreso sin soltar tensión.',
            },
            {
                'name': 'Press de hombros pisando la banda',
                'sets': sets_acc,
                'reps': '10-12',
                'rest': '60 seg',
                'note': 'Abdomen firme durante todo el recorrido.',
            },
            {
                'name': 'Plancha abdominal',
                'sets': sets_acc,
                'reps': '35-45 seg' if is_inter else '25-35 seg',
                'rest': '60 seg',
                'note': 'Respira fluido manteniendo glúteos y abdomen activos.',
            },
        ]
        routine_b = [
            {
                'name': 'Peso muerto rumano pisando la banda',
                'sets': sets_main,
                'reps': '12-15',
                'rest': '75 seg',
                'note': 'Siente el trabajo en isquiotibiales y glúteos al extender la cadera.',
            },
            {
                'name': 'Zancadas con banda bajo el pie delantero',
                'sets': sets_main,
                'reps': '10 por pierna',
                'rest': '75 seg',
                'note': 'Baja vertical y empuja fuerte con la pierna de adelante.',
            },
            {
                'name': 'Jalón / Face pull con banda a altura del pecho',
                'sets': sets_main,
                'reps': '15',
                'rest': '60 seg',
                'note': 'Lleva las manos hacia los costados de la cara con codos altos.',
            },
            {
                'name': 'Flexiones de brazos',
                'sets': sets_acc,
                'reps': '8-15',
                'rest': '75 seg',
                'note': 'Ajusta la inclinación en silla o suelo según tu fuerza actual.',
            },
            {
                'name': 'Puente de glúteo con banda sobre rodillas',
                'sets': sets_acc,
                'reps': '15',
                'rest': '60 seg',
                'note': 'Empuja levemente las rodillas hacia afuera contra la banda.',
            },
        ]
    else:  # BODYWEIGHT
        routine_a = [
            {
                'name': 'Sentadilla con peso corporal (bajada en 3 seg)',
                'sets': sets_main,
                'reps': '12-18' if is_inter else '10-15',
                'rest': '75 seg',
                'note': 'Controla 3 segundos al bajar y sube con energía.',
            },
            {
                'name': 'Flexiones de brazos (en suelo o inclinadas)',
                'sets': sets_main,
                'reps': '8-15',
                'rest': '75 seg',
                'note': 'Cuerpo en línea recta; usa una silla o mesa si necesitas menos carga.',
            },
            {
                'name': 'Remo invertido bajo mesa firme o toalla en puerta',
                'sets': sets_main,
                'reps': '8-12',
                'rest': '75 seg',
                'note': 'Si no tienes barra/mesa segura, haz "ángeles en el suelo" boca abajo.',
            },
            {
                'name': 'Flexiones en pica (hombros)',
                'sets': sets_acc,
                'reps': '6-10',
                'rest': '75 seg',
                'note': 'Cadera arriba en V invertida, baja la cabeza hacia adelante.',
            },
            {
                'name': 'Plancha abdominal',
                'sets': sets_acc,
                'reps': '35-45 seg' if is_inter else '25-35 seg',
                'rest': '60 seg',
                'note': 'Mantén la mirada en el suelo y evita hundir la zona lumbar.',
            },
        ]
        routine_b = [
            {
                'name': 'Zancadas atrás alternadas',
                'sets': sets_main,
                'reps': '10-12 por pierna',
                'rest': '75 seg',
                'note': 'Cuida que la rodilla delantera siga la línea de los dedos del pie.',
            },
            {
                'name': 'Puente de glúteo a una pierna (o bilateral)',
                'sets': sets_main,
                'reps': '10-12 por pierna',
                'rest': '60 seg',
                'note': 'Pausa 1 segundo arriba apretando el glúteo.',
            },
            {
                'name': 'Fondos de tríceps en silla firme',
                'sets': sets_main,
                'reps': '10-15',
                'rest': '75 seg',
                'note': 'Baja con los codos hacia atrás sin encoger los hombros.',
            },
            {
                'name': 'Superman / elevaciones dorsales en colchoneta',
                'sets': sets_acc,
                'reps': '12-15',
                'rest': '60 seg',
                'note': 'Fortalece espalda alta y lumbar con movimiento suave.',
            },
            {
                'name': 'Dead bug (bicho muerto) abdominal',
                'sets': sets_acc,
                'reps': '10 por lado',
                'rest': '60 seg',
                'note': 'Mantén la espalda baja pegada al suelo en todo momento.',
            },
        ]

    return routine_a, routine_b


def build_fitness_plan(profile: UserProfile) -> dict:
    """Construye el plan completo de consejos, caminata y rutinas A/B en casa."""
    warning = None
    if profile.is_underweight_losing:
        warning = (
            'Atención: tu IMC actual está en rango de bajo peso, pero seleccionaste "Bajar de peso". '
            'En este escenario no recomendamos seguir bajando; te sugerimos cambiar tu objetivo a '
            '"Mantener peso" o "Ganar músculo" en tu perfil y consultar con un profesional de la salud.'
        )

    routine_a, routine_b = _get_routines(profile.equipment, profile.training_level)

    schedule = []
    for day_idx in range(1, profile.training_days + 1):
        is_a = (day_idx % 2) == 1
        schedule.append({
            'day': f'Día {day_idx}',
            'code': 'A' if is_a else 'B',
            'label': 'Rutina A (Empuje + Cuádriceps + Core)' if is_a else 'Rutina B (Cadena posterior + Brazos)',
        })

    warmup = [
        '2 minutos de movilidad articular: círculos de hombros, cadera y tobillos.',
        '2 minutos de activación suave: marcha en el lugar o jumping jacks sin impacto.',
        '1 serie liviana (8 repeticiones) del primer ejercicio antes de empezar con peso.',
    ]

    progression = [
        'Usa la regla de doble progresión: cuando completes el máximo de repeticiones con buena técnica en todas las series, sube un poco el peso o la dificultad.',
        'Deja siempre 1 a 2 repeticiones "en reserva" (no llegues a deformar la técnica).',
        'Descansa al menos un día entre sesiones si entrenas 2 o 3 veces por semana.',
    ]

    return {
        'warning': warning,
        'tips': _get_bmi_and_goal_tips(profile),
        'walking': _get_walking_plan(profile),
        'warmup': warmup,
        'progression': progression,
        'schedule': schedule,
        'routine_a': routine_a,
        'routine_b': routine_b,
    }
