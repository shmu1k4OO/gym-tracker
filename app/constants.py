"""Справочники упражнений.

ВАЖНО: при добавлении упражнения обновляйте ОБА словаря EXERCISE_NAMES
и EXERCISE_CATEGORIES, а также массив EXERCISES в index.html (id должны совпадать).
"""

EXERCISE_NAMES = {
    # Грудь
    "bench_press": "Жим лежа",
    "dumbbell bench press on a horizontal bench": "Жим гантелей на скамье",
    "dumbbell bench press": "Жим гантелей в наклоне",
    "breeding in a crossover": "Разведения в кроссовере",
    "butterfly on the chest": "Бабочка",
    "machine chest press": "Жим от груди в тренажёре",
    "incline barbell bench press": "Жим штанги на наклонной скамье",
    # Ноги
    "squat": "Присед",
    "deadlift": "Становая тяга",
    "leg press in the simulator": "Жим ногами платформы",
    "leg curls and extensions in a machine": "Сгибания в тренажёре",
    "leg extensions in a machine": "Разгибания в тренажёре",
    "romanian deadlift": "Румынская тяга",
    # Спина
    "pull-ups": "Подтягивания",
    "the thrust of the vertical block to the chest": "Тяга вертикального блока к груди",
    "the thrust of the vertical block": "Тяга вертикального блока",
    "horizontal block thrust": "Тяга горизонтального блока",
    "horizontal block thrust to the chest": "Тяга горизонтального блока к груди",
    "barbell bent-over row": "Тяга штанги в наклоне",
    "dumbbell shrugs": "Шраги с гантелями",
    "barbell shrugs in the simulator": "Шраги в смите",
    "chest-supported row": "Гребная тяга с упором в грудь",
    "dumbbell rows lying on a bench": "Тяга гантелей лежа на скамье",
    "dumbbell rows with knee support": "Тяга гантелей с упором в колено",
    "single-arm cable abduction": "Отведения в блоке одной рукой",
    "pullover": "Пуловер",
    # Руки
    "swing with dumbbells to the sides": "Махи в стороны",
    "rear delt fly": "Бабочка на заднюю дельту",
    "shoulder press": "Жим гантелей сидя",
    "reverse-grip barbell curl": "Бицепс со штангой обратным хватом",
    "lifting a barbell on biceps": "Подъём штанги на бицепс",
    "lifting a dumbells on biceps": "Подъём на бицепс с гантелями",
    "incline barbell triceps extension": "Трицепс со штангой под углом 30°",
    "french dumbbell bench press": "Французский жим",
    "biceps hammers": "Молотки на бицепс",
    "bicep in the bicep machine": "Бицепс в бицепс машине",
    "triceps in the triceps machine": "Трицепс в трицепс машине",
    "triceps pushdown V": "Трицепс в блоке V-образный",
    "triceps pushdown C": "Трицепс в блоке с канатом",
    "bicep in a bent‑over position with a barbell": "Бицепс в наклоне с штангой",
    "biceps in a lying incline position with dumbbells": "Бицепс в наклоне лежа с гантелями",
    "spider curls with dumbbells": "Спайдер кёрлс с гантелями(на пик бицепса)",
    "reverse pec deck for rear delts": "Обратная бабочка на заднюю дельту",
    "military press": "Армейский жим",
    "overhead dumbbell triceps extension": "Трицепс с гантелью из-за головы",
    "wrist curls": "Сгибания запястий (предплечье)",
    "reverse wrist curls": "Разгибания запястий (предплечье)",
}


EXERCISE_CATEGORIES = {
    # Грудь
    "bench_press": "Грудь",
    "dumbbell bench press on a horizontal bench": "Грудь",
    "dumbbell bench press": "Грудь",
    "breeding in a crossover": "Грудь",
    "butterfly on the chest": "Грудь",
    "machine chest press": "Грудь",
    "incline barbell bench press": "Грудь",
    # Ноги
    "squat": "Ноги",
    "deadlift": "Ноги",
    "leg press in the simulator": "Ноги",
    "leg curls and extensions in a machine": "Ноги",
    "leg extensions in a machine": "Ноги",
    "romanian deadlift": "Ноги",
    # Спина
    "pull-ups": "Спина",
    "the thrust of the vertical block to the chest": "Спина",
    "the thrust of the vertical block": "Спина",
    "horizontal block thrust": "Спина",
    "horizontal block thrust to the chest": "Спина",
    "barbell bent-over row": "Спина",
    "dumbbell shrugs": "Спина",
    "barbell shrugs in the simulator": "Спина",
    "chest-supported row": "Спина",
    "dumbbell rows lying on a bench": "Спина",
    "dumbbell rows with knee support": "Спина",
    "single-arm cable abduction": "Спина",
    "pullover": "Спина",
    # Руки
    "swing with dumbbells to the sides": "Руки",
    "rear delt fly": "Руки",
    "shoulder press": "Руки",
    "reverse-grip barbell curl": "Руки",
    "lifting a barbell on biceps": "Руки",
    "lifting a dumbells on biceps": "Руки",
    "incline barbell triceps extension": "Руки",
    "french dumbbell bench press": "Руки",
    "biceps hammers": "Руки",
    "bicep in the bicep machine": "Руки",
    "triceps in the triceps machine": "Руки",
    "triceps pushdown V": "Руки",
    "triceps pushdown C": "Руки",
    "bicep in a bent‑over position with a barbell": "Руки",
    "biceps in a lying incline position with dumbbells": "Руки",
    "spider curls with dumbbells": "Руки",
    "reverse pec deck for rear delts": "Руки",
    "military press": "Руки",
    "overhead dumbbell triceps extension": "Руки",
    "wrist curls": "Руки",
    "reverse wrist curls": "Руки",
}


# --- Метаданные справочника упражнений (для таблицы exercises в БД) ---

# Уровень подготовки атлета (категориальный признак для ML).
LEVELS = {
    "novice": "Новичок",
    "intermediate": "Средний",
    "advanced": "Продвинутый",
}

# Слаги мышечных групп для callback_data (ASCII вместо кириллицы).
CATEGORY_SLUGS = {
    "Грудь": "chest",
    "Спина": "back",
    "Ноги": "legs",
    "Руки": "arms",
}
SLUG_TO_CATEGORY = {slug: category for category, slug in CATEGORY_SLUGS.items()}

# Тип спортивного инвентаря (оборудования) для каждого упражнения.
EXERCISE_EQUIPMENT = {
    # Грудь
    "bench_press": "Штанга",
    "dumbbell bench press on a horizontal bench": "Гантели",
    "dumbbell bench press": "Гантели",
    "breeding in a crossover": "Блок",
    "butterfly on the chest": "Тренажёр",
    "machine chest press": "Тренажёр",
    "incline barbell bench press": "Штанга",
    # Ноги
    "squat": "Штанга",
    "deadlift": "Штанга",
    "leg press in the simulator": "Тренажёр",
    "leg curls and extensions in a machine": "Тренажёр",
    "leg extensions in a machine": "Тренажёр",
    "romanian deadlift": "Штанга",
    # Спина
    "pull-ups": "Собственный вес",
    "the thrust of the vertical block to the chest": "Блок",
    "the thrust of the vertical block": "Блок",
    "horizontal block thrust": "Блок",
    "horizontal block thrust to the chest": "Блок",
    "barbell bent-over row": "Штанга",
    "dumbbell shrugs": "Гантели",
    "barbell shrugs in the simulator": "Штанга",
    "chest-supported row": "Тренажёр",
    "dumbbell rows lying on a bench": "Гантели",
    "dumbbell rows with knee support": "Гантели",
    "single-arm cable abduction": "Блок",
    "pullover": "Гантели",
    # Руки
    "swing with dumbbells to the sides": "Гантели",
    "rear delt fly": "Тренажёр",
    "shoulder press": "Гантели",
    "reverse-grip barbell curl": "Штанга",
    "lifting a barbell on biceps": "Штанга",
    "lifting a dumbells on biceps": "Гантели",
    "incline barbell triceps extension": "Штанга",
    "french dumbbell bench press": "Гантели",
    "biceps hammers": "Гантели",
    "bicep in the bicep machine": "Тренажёр",
    "triceps in the triceps machine": "Тренажёр",
    "triceps pushdown V": "Блок",
    "triceps pushdown C": "Блок",
    "bicep in a bent‑over position with a barbell": "Штанга",
    "biceps in a lying incline position with dumbbells": "Гантели",
    "spider curls with dumbbells": "Гантели",
    "reverse pec deck for rear delts": "Тренажёр",
    "military press": "Штанга",
    "overhead dumbbell triceps extension": "Гантели",
    "wrist curls": "Штанга",
    "reverse wrist curls": "Штанга",
}

# Весовой коэффициент сложности (для нормализации данных в ML).
EXERCISE_DIFFICULTY = {
    "bench_press": 1.0,
    "dumbbell bench press on a horizontal bench": 0.9,
    "dumbbell bench press": 0.95,
    "breeding in a crossover": 0.7,
    "butterfly on the chest": 0.6,
    "machine chest press": 0.75,
    "incline barbell bench press": 1.05,
    "squat": 1.1,
    "deadlift": 1.2,
    "leg press in the simulator": 0.85,
    "leg curls and extensions in a machine": 0.6,
    "leg extensions in a machine": 0.6,
    "romanian deadlift": 1.0,
    "pull-ups": 1.0,
    "the thrust of the vertical block to the chest": 0.8,
    "the thrust of the vertical block": 0.8,
    "horizontal block thrust": 0.8,
    "horizontal block thrust to the chest": 0.8,
    "barbell bent-over row": 1.0,
    "dumbbell shrugs": 0.6,
    "barbell shrugs in the simulator": 0.6,
    "chest-supported row": 0.8,
    "dumbbell rows lying on a bench": 0.85,
    "dumbbell rows with knee support": 0.85,
    "single-arm cable abduction": 0.6,
    "pullover": 0.7,
    "swing with dumbbells to the sides": 0.6,
    "rear delt fly": 0.6,
    "shoulder press": 0.85,
    "reverse-grip barbell curl": 0.7,
    "lifting a barbell on biceps": 0.75,
    "lifting a dumbells on biceps": 0.7,
    "incline barbell triceps extension": 0.7,
    "french dumbbell bench press": 0.7,
    "biceps hammers": 0.7,
    "bicep in the bicep machine": 0.6,
    "triceps in the triceps machine": 0.6,
    "triceps pushdown V": 0.6,
    "triceps pushdown C": 0.6,
    "bicep in a bent‑over position with a barbell": 0.7,
    "biceps in a lying incline position with dumbbells": 0.7,
    "spider curls with dumbbells": 0.7,
    "reverse pec deck for rear delts": 0.6,
    "military press": 1.0,
    "overhead dumbbell triceps extension": 0.7,
    "wrist curls": 0.4,
    "reverse wrist curls": 0.4,
}

# Упражнения, выполняемые с собственным весом (вес тела как основная нагрузка).
BODYWEIGHT_EXERCISES = {"pull-ups"}

# Единый список упражнений для сидирования таблицы exercises.
# Собирается из справочников выше, чтобы не дублировать данные.
EXERCISES = [
    {
        "id": ex_id,
        "name": name,
        "muscle_group": EXERCISE_CATEGORIES.get(ex_id, ""),
        "equipment": EXERCISE_EQUIPMENT.get(ex_id, "Разное"),
        "difficulty_coeff": EXERCISE_DIFFICULTY.get(ex_id, 1.0),
        "is_bodyweight": 1 if ex_id in BODYWEIGHT_EXERCISES else 0,
    }
    for ex_id, name in EXERCISE_NAMES.items()
]
