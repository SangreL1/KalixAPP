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
    else:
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
    """Retorna (rutina_a, rutina_b) con guía visual y pasos claros."""
    is_inter = level == UserProfile.LEVEL_INTERMEDIATE
    sets_main = 4 if is_inter else 3
    sets_acc = 3 if is_inter else 2

    if equipment == UserProfile.EQUIPMENT_DUMBBELLS:
        routine_a = [
            {
                'name': 'Sentadilla copa (Goblet squat) con mancuerna',
                'svg': 'squat',
                'zone': 'Piernas y glúteos',
                'sets': sets_main,
                'reps': '10-12' if is_inter else '10',
                'rest': '90 seg',
                'note': 'Sostén una mancuerna pegada al pecho, baja llevando la cadera atrás y empuja con toda la planta del pie.',
            },
            {
                'name': 'Press de pecho en el suelo con mancuernas',
                'svg': 'press',
                'zone': 'Pecho y tríceps',
                'sets': sets_main,
                'reps': '8-12',
                'rest': '90 seg',
                'note': 'Acostado boca arriba con rodillas dobladas, baja los codos a 45° hasta tocar suave el suelo y empuja arriba.',
            },
            {
                'name': 'Remo a un brazo apoyado en silla o cama',
                'svg': 'row',
                'zone': 'Espalda y postura',
                'sets': sets_main,
                'reps': '10-12 por lado',
                'rest': '75 seg',
                'note': 'Apoya una mano en una silla, espalda recta y tira la mancuerna hacia tu cadera apretando la espalda.',
            },
            {
                'name': 'Press militar de pie con mancuernas',
                'svg': 'press',
                'zone': 'Hombros',
                'sets': sets_acc,
                'reps': '8-10',
                'rest': '75 seg',
                'note': 'De pie con abdomen firme, empuja las mancuernas sobre la cabeza sin arquear la espalda baja.',
            },
            {
                'name': 'Plancha abdominal',
                'svg': 'plank',
                'zone': 'Abdomen y core',
                'sets': sets_acc,
                'reps': '35-45 seg' if is_inter else '25-35 seg',
                'rest': '60 seg',
                'note': 'Antebrazos apoyados, cuerpo recto como tabla y glúteos apretados sin dejar caer la cadera.',
            },
        ]
        routine_b = [
            {
                'name': 'Peso muerto rumano con mancuernas',
                'svg': 'deadlift',
                'zone': 'Isquios y glúteos',
                'sets': sets_main,
                'reps': '10-12',
                'rest': '90 seg',
                'note': 'Rodillas apenas dobladas, lleva la cadera hacia atrás deslizando las mancuernas pegadas a los muslos.',
            },
            {
                'name': 'Zancadas (estocadas) alternadas con mancuernas',
                'svg': 'lunge',
                'zone': 'Piernas y glúteos',
                'sets': sets_main,
                'reps': '8-10 por pierna',
                'rest': '90 seg',
                'note': 'Da un paso firme, baja la rodilla trasera hacia el suelo con el torso erguido y vuelve.',
            },
            {
                'name': 'Flexiones de brazos (en suelo o inclinadas)',
                'svg': 'pushup',
                'zone': 'Pecho y brazos',
                'sets': sets_main,
                'reps': 'Al fallo técnico (-2 reps)',
                'rest': '75 seg',
                'note': 'Manos al ancho de hombros, baja el pecho controlado y sube empujando firme. Puedes apoyar manos en una silla si estás partiendo.',
            },
            {
                'name': 'Curl de bíceps + extensión de tríceps',
                'svg': 'arms',
                'zone': 'Brazos',
                'sets': sets_acc,
                'reps': '12 de cada uno',
                'rest': '60 seg',
                'note': 'Codos pegados al cuerpo al hacer bíceps, sin balancear la espalda.',
            },
            {
                'name': 'Puente de glúteo con mancuerna sobre la cadera',
                'svg': 'bridge',
                'zone': 'Glúteos',
                'sets': sets_acc,
                'reps': '12-15',
                'rest': '60 seg',
                'note': 'Acostado boca arriba, sube la cadera apretando glúteos 1 segundo arriba y baja controlado.',
            },
        ]
    elif equipment == UserProfile.EQUIPMENT_BANDS:
        routine_a = [
            {
                'name': 'Sentadilla pisando la banda elástica',
                'svg': 'squat',
                'zone': 'Piernas y glúteos',
                'sets': sets_main,
                'reps': '12-15',
                'rest': '75 seg',
                'note': 'Pisa la banda al ancho de hombros, súbela a tus hombros y baja manteniendo la espalda recta.',
            },
            {
                'name': 'Remo sentado con banda enganchada en los pies',
                'svg': 'row',
                'zone': 'Espalda y postura',
                'sets': sets_main,
                'reps': '12-15',
                'rest': '75 seg',
                'note': 'Siéntate con piernas extendidas, pecho abierto y tira los codos atrás juntando escápulas.',
            },
            {
                'name': 'Press de pecho con banda por detrás de la espalda',
                'svg': 'pushup',
                'zone': 'Pecho y tríceps',
                'sets': sets_main,
                'reps': '12-15',
                'rest': '75 seg',
                'note': 'Pasa la banda tras tu espalda alta y empuja al frente controlando el regreso.',
            },
            {
                'name': 'Press de hombros pisando la banda',
                'svg': 'press',
                'zone': 'Hombros',
                'sets': sets_acc,
                'reps': '10-12',
                'rest': '60 seg',
                'note': 'Abdomen firme durante todo el empuje vertical.',
            },
            {
                'name': 'Plancha abdominal',
                'svg': 'plank',
                'zone': 'Abdomen y core',
                'sets': sets_acc,
                'reps': '35-45 seg' if is_inter else '25-35 seg',
                'rest': '60 seg',
                'note': 'Respira fluido manteniendo glúteos y abdomen activos.',
            },
        ]
        routine_b = [
            {
                'name': 'Peso muerto rumano pisando la banda',
                'svg': 'deadlift',
                'zone': 'Isquios y glúteos',
                'sets': sets_main,
                'reps': '12-15',
                'rest': '75 seg',
                'note': 'Empuja la cadera hacia atrás y sube apretando glúteos.',
            },
            {
                'name': 'Zancadas con banda bajo el pie delantero',
                'svg': 'lunge',
                'zone': 'Piernas y glúteos',
                'sets': sets_main,
                'reps': '10 por pierna',
                'rest': '75 seg',
                'note': 'Baja vertical y empuja fuerte con la pierna de adelante.',
            },
            {
                'name': 'Face pull con banda a altura del pecho',
                'svg': 'row',
                'zone': 'Espalda alta',
                'sets': sets_main,
                'reps': '15',
                'rest': '60 seg',
                'note': 'Lleva las manos hacia los costados de la cara con codos altos.',
            },
            {
                'name': 'Flexiones de brazos',
                'svg': 'pushup',
                'zone': 'Pecho y brazos',
                'sets': sets_acc,
                'reps': '8-15',
                'rest': '75 seg',
                'note': 'Ajusta la inclinación en silla o suelo según tu fuerza actual.',
            },
            {
                'name': 'Puente de glúteo con banda sobre rodillas',
                'svg': 'bridge',
                'zone': 'Glúteos',
                'sets': sets_acc,
                'reps': '15',
                'rest': '60 seg',
                'note': 'Empuja levemente las rodillas hacia afuera contra la banda al subir.',
            },
        ]
    else:
        routine_a = [
            {
                'name': 'Sentadilla con peso corporal (bajada en 3 seg)',
                'svg': 'squat',
                'zone': 'Piernas y glúteos',
                'sets': sets_main,
                'reps': '12-18' if is_inter else '10-15',
                'rest': '75 seg',
                'note': 'Controla 3 segundos al bajar, rodillas alineadas con los pies y sube con energía.',
            },
            {
                'name': 'Flexiones de brazos (en suelo o inclinadas)',
                'svg': 'pushup',
                'zone': 'Pecho y brazos',
                'sets': sets_main,
                'reps': '8-15',
                'rest': '75 seg',
                'note': 'Cuerpo en línea recta; apoya las manos en una silla o mesa firme si necesitas menos carga.',
            },
            {
                'name': 'Remo invertido bajo mesa firme o espalda en suelo',
                'svg': 'row',
                'zone': 'Espalda y postura',
                'sets': sets_main,
                'reps': '8-12',
                'rest': '75 seg',
                'note': 'Tira llevando el pecho hacia arriba o haz elevaciones de espalda boca abajo.',
            },
            {
                'name': 'Flexiones en pica (hombros)',
                'svg': 'press',
                'zone': 'Hombros',
                'sets': sets_acc,
                'reps': '6-10',
                'rest': '75 seg',
                'note': 'Cadera arriba en V invertida, baja la cabeza hacia adelante entre las manos.',
            },
            {
                'name': 'Plancha abdominal',
                'svg': 'plank',
                'zone': 'Abdomen y core',
                'sets': sets_acc,
                'reps': '35-45 seg' if is_inter else '25-35 seg',
                'rest': '60 seg',
                'note': 'Mira al suelo y evita hundir la zona lumbar.',
            },
        ]
        routine_b = [
            {
                'name': 'Zancadas atrás alternadas',
                'svg': 'lunge',
                'zone': 'Piernas y glúteos',
                'sets': sets_main,
                'reps': '10-12 por pierna',
                'rest': '75 seg',
                'note': 'Da un paso atrás largo y baja controlado manteniendo el pecho erguido.',
            },
            {
                'name': 'Puente de glúteo a una pierna (o bilateral)',
                'svg': 'bridge',
                'zone': 'Glúteos',
                'sets': sets_main,
                'reps': '10-12 por pierna',
                'rest': '60 seg',
                'note': 'Pausa 1 segundo arriba apretando el glúteo.',
            },
            {
                'name': 'Fondos de tríceps en silla firme',
                'svg': 'arms',
                'zone': 'Tríceps y brazos',
                'sets': sets_main,
                'reps': '10-15',
                'rest': '75 seg',
                'note': 'Manos al borde de la silla, baja con los codos hacia atrás sin encoger los hombros.',
            },
            {
                'name': 'Elevaciones dorsales en colchoneta',
                'svg': 'deadlift',
                'zone': 'Espalda baja',
                'sets': sets_acc,
                'reps': '12-15',
                'rest': '60 seg',
                'note': 'Boca abajo, despega suave el pecho del suelo apretando espalda alta.',
            },
            {
                'name': 'Crunch bicicleta controlado',
                'svg': 'crunch',
                'zone': 'Abdomen',
                'sets': sets_acc,
                'reps': '16-20 totales',
                'rest': '60 seg',
                'note': 'Lleva el codo hacia la rodilla contraria sin tirar del cuello.',
            },
        ]

    return routine_a, routine_b


def _get_targeted_blocks() -> list[dict]:
    """Bloques focalizados por zona, incluyendo 'Bajar la panza'."""
    return [
        {
            'id': 'panza',
            'title': 'Bajar la panza (Abdomen + Quema grasa)',
            'subtitle': (
                'La grasa abdominal baja combinando tu déficit calórico + caminata + estos ejercicios '
                'para activar el gasto calórico y afirmar el abdomen (10-12 min al final de tu rutina).'
            ),
            'exercises': [
                {
                    'name': 'Escaladores (Mountain Climbers)',
                    'svg': 'mountain_climber',
                    'sets': 3,
                    'reps': '30 seg activos',
                    'rest': '30 seg',
                    'note': 'En posición de plancha alta, lleva una rodilla al pecho alternando rápido sin subir la cadera.',
                },
                {
                    'name': 'Crunch bicicleta controlado',
                    'svg': 'crunch',
                    'sets': 3,
                    'reps': '16-20 totales',
                    'rest': '40 seg',
                    'note': 'Gira el tronco llevando hombro hacia la rodilla contraria; exhala al subir.',
                },
                {
                    'name': 'Elevación de piernas acostado',
                    'svg': 'leg_raise',
                    'sets': 3,
                    'reps': '10-12',
                    'rest': '45 seg',
                    'note': 'Manos bajo los glúteos para proteger la espalda baja; baja las piernas lento sin tocar el suelo.',
                },
                {
                    'name': 'Plancha abdominal firme',
                    'svg': 'plank',
                    'sets': 3,
                    'reps': '30-45 seg',
                    'rest': '45 seg',
                    'note': 'Mete el ombligo hacia adentro apretando abdomen y glúteos todo el tiempo.',
                },
            ],
        },
        {
            'id': 'piernas',
            'title': 'Glúteos y piernas firmes',
            'subtitle': 'Ejercicios clave para tonificar tren inferior y aumentar tu gasto diario.',
            'exercises': [
                {
                    'name': 'Sentadilla profunda controlada',
                    'svg': 'squat',
                    'sets': 3,
                    'reps': '12-15',
                    'rest': '60 seg',
                    'note': 'Baja en 3 segundos hasta que el muslo quede paralelo al suelo y sube empujando con talones.',
                },
                {
                    'name': 'Zancadas atrás alternadas',
                    'svg': 'lunge',
                    'sets': 3,
                    'reps': '10 por pierna',
                    'rest': '60 seg',
                    'note': 'Paso largo atrás cuidando que la rodilla delantera no se vaya hacia adentro.',
                },
                {
                    'name': 'Puente de glúteo con pausa arriba',
                    'svg': 'bridge',
                    'sets': 3,
                    'reps': '15',
                    'rest': '45 seg',
                    'note': 'Sostén 2 segundos arriba apretando fuerte los glúteos en cada repetición.',
                },
            ],
        },
        {
            'id': 'brazos',
            'title': 'Brazos, pecho y mejor postura',
            'subtitle': 'Ideal para evitar flacidez en brazos y aliviar tensión de espalda por estar sentado.',
            'exercises': [
                {
                    'name': 'Flexiones de brazos (inclinadas o suelo)',
                    'svg': 'pushup',
                    'sets': 3,
                    'reps': '8-12',
                    'rest': '60 seg',
                    'note': 'Codos a 45° del cuerpo; usa apoyo elevado si necesitas menos intensidad.',
                },
                {
                    'name': 'Remo unilateral o con banda',
                    'svg': 'row',
                    'sets': 3,
                    'reps': '12 por lado',
                    'rest': '60 seg',
                    'note': 'Junta los omóplatos atrás en cada repetición para fortalecer postura.',
                },
                {
                    'name': 'Fondos de tríceps en silla',
                    'svg': 'arms',
                    'sets': 3,
                    'reps': '10-12',
                    'rest': '60 seg',
                    'note': 'Baja pegado a la silla flexionando codos hacia atrás.',
                },
            ],
        },
    ]


def build_fitness_plan(profile: UserProfile) -> dict:
    """Construye el plan completo de consejos, caminata, rutinas A/B y bloques por zona."""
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
        'targeted_blocks': _get_targeted_blocks(),
    }
