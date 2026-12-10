"""Workout plans inspired by public sessions and adapted to the user's profile."""

import secrets

from gymbot.gleb.core import select_program
from gymbot.maxim.ui.common import Flow, home_button, keyboard, screen
from gymbot.maxim.ui.workout import training
from gymbot.robert.content import EXPERIENCE_NAMES, GROUP_NAMES

WORKOUTS = {
    "foundation": {
        "program": "star_arnold_foundation",
        "category": "home",
        "button": "Арнольд · новичок",
        "title": "Арнольд · база для новичка",
        "role": "Бодибилдер и актёр",
        "bio": "Арнольд Шварценеггер — бодибилдер и актёр, чьё имя стало одним из самых узнаваемых в силовом спорте. В Arnold’s Pump Club он делится материалами о движении, привычках и тренировках. В его советах начинающим часто встречается простая мысль: сначала найди действие, которое можешь выполнить регулярно. Здесь мы используем отдельные идеи из опубликованного материала, а не пытаемся повторить подготовку профессионального бодибилдера. Открой план ниже и посмотри, как он адаптирован к твоей анкете.",
        "profile": "https://arnoldspumpclub.com/",
        "description": "Основа — приседание и отжимание из начального плана Pump Club. Дома бот заменяет приседание мостом; тяга, плечи и руки добавлены нами для полноценного занятия.",
        "source": "https://arnoldspumpclub.com/blogs/newsletter/welcome-pump-app",
    },
    "fullbody": {
        "program": "star_arnold_fullbody",
        "category": "gym",
        "button": "Арнольд · всё тело",
        "title": "Арнольд · всё тело",
        "role": "Бодибилдер и актёр",
        "bio": "Арнольд Шварценеггер — бодибилдер и актёр, чьё имя стало одним из самых узнаваемых в силовом спорте. В Arnold’s Pump Club он делится материалами о движении, привычках и тренировках. В его советах начинающим часто встречается простая мысль: сначала найди действие, которое можешь выполнить регулярно. Здесь мы используем отдельные идеи из опубликованного материала, а не пытаемся повторить подготовку профессионального бодибилдера. Открой план ниже и посмотри, как он адаптирован к твоей анкете.",
        "profile": "https://arnoldspumpclub.com/",
        "description": "План по мотивам тренировки всего тела из Pump Club: приседание, тяга, жим, жим плеч и сгибание рук. Нагрузка подбирается по анкете.",
        "source": "https://arnoldspumpclub.com/blogs/newsletter/fitness-everyone",
    },
    "hemsworth": {
        "program": "star_hemsworth_tour",
        "category": "gym",
        "button": "Крис Хемсворт",
        "title": "Крис Хемсворт · всё тело",
        "role": "Актёр и основатель Centr",
        "bio": "Крис Хемсворт — австралийский актёр, известный по роли Тора. Вместе с командой тренеров он создал платформу Centr, где силовая подготовка сочетается с другими форматами активности. Для бота взята опубликованная силовая сессия #TrainCentr: знакомые движения с гантелями объединены в занятие всего тела. Это доступная версия из нашего каталога упражнений, с заменами и объёмом по анкете. Она не копирует режим подготовки Хемсворта к съёмкам.",
        "profile": "https://centr.com/blogs/thewarmup/meet-the-team",
        "description": "Силовая часть опубликованной тренировки #TrainCentr: тяга, сгибание рук, приседание, жим груди и жим плеч. Часть движений с гантелями заменена близкими упражнениями каталога.",
        "source": "https://centr.com/blogs/features/train3",
    },
    "girvan": {
        "program": "star_girvan_epic",
        "category": "gym",
        "button": "Кэролайн Гирван",
        "title": "Кэролайн Гирван · силовой круг",
        "role": "Автор силовых программ",
        "bio": "Кэролайн Гирван — автор структурированных силовых программ и домашних тренировок. В её материалах есть последовательности занятий с гантелями и собственным весом; известные серии доступны на YouTube. Её подход делает акцент на плане, который можно выполнять последовательно. Наш вариант опирается на опубликованное занятие EPIC Heat: вместо таймера бот предлагает подходы и повторы из анкеты. Перед началом можно изучить все движения и доступные замены.",
        "profile": "https://carolinegirvan.com/",
        "description": "По мотивам EPIC Heat: приседание, тяга, жимы, отжимания и упражнение для ягодиц. Оригинал проходит по таймеру; в боте подходы и повторы подстроены под анкету.",
        "source": "https://www.youtube.com/watch?v=a84K4PYiYyc",
    },
    "nippard": {
        "program": "star_nippard_minimal",
        "category": "gym",
        "button": "Джефф Ниппард",
        "title": "Джефф Ниппард · силовая база",
        "role": "Бодибилдер и фитнес-преподаватель",
        "bio": "Джефф Ниппард — натуральный бодибилдер и автор образовательных материалов о силовых тренировках. Его биохимическое образование и опыт в бодибилдинге и пауэрлифтинге стали основой подхода, в котором практику объясняют через исследования. Для этой карточки выбран его материал о минималистичном плане: тренировка должна иметь понятную задачу и вписываться в доступное время. В боте представлены адаптированные упражнения, а не полная авторская программа Ниппарда.",
        "profile": "https://jeffnippard.com/pages/about",
        "description": "По мотивам его двухдневного минималистичного плана: жим, приседание, тяга и сгибание рук объединены в один день. Жим плеч добавлен нами; схема подходов адаптирована.",
        "source": "https://jeffnippard.com/blogs/news/the-best-science-based-minimalist-workout-plan-under-45-mins",
    },
    "rock": {
        "program": "star_rock_hercules",
        "category": "gym",
        "button": "Скала Джонсон",
        "title": "Скала · силовая тренировка",
        "role": "Актёр и бывший рестлер",
        "bio": "Дуэйн «Скала» Джонсон — актёр и бывший рестлер WWE, известный многолетней силовой подготовкой. Для фильма «Геркулес» его тренировочную программу составлял Дэйв Риенци. Профессиональный режим актёра не рассчитан на прямое повторение новичком. Поэтому здесь выбраны знакомые движения для основных групп мышц и собраны в отдельное занятие. Число подходов и повторы определяются твоей анкетой; это наш вариант по мотивам опубликованного плана.",
        "profile": "https://www.wwe.com/superstars/the-rock",
        "description": "По мотивам пятидневной программы Риенци для Джонсона: движения для спины, груди, ног, плеч и рук собраны в одно занятие. Это наш вариант, а не день из оригинального расписания.",
        "source": "https://www.muscleandfitness.com/workout-plan/workouts/athletecelebrity-workouts/rocks-4-week-plan-herculean-physique/",
    },
    "wicks": {
        "program": "star_wicks_strength",
        "category": "home",
        "button": "Джо Уикс",
        "title": "Джо Уикс · силовая",
        "role": "Фитнес-тренер The Body Coach",
        "bio": "Джо Уикс — британский фитнес-тренер и автор проекта The Body Coach. Его форматы делают домашние занятия понятными широкой аудитории: можно открыть тренировку и двигаться вместе с ведущим. Для нашей версии выбран опубликованный комплекс с гантелями. Интервалы из видео заменены обычными подходами и повторами, чтобы результаты сохранялись в дневнике и сравнивались между занятиями. Набор упражнений дополнительно проверяется по месту и отмеченным ограничениям.",
        "profile": "https://www.thebodycoach.com/authors/joe-wicks/",
        "description": "По мотивам его тренировки с гантелями: приседание, тяга, жим груди и плеч, сгибание рук. В оригинале интервалы по времени; здесь — подходы по анкете и доступные упражнения каталога.",
        "source": "https://www.youtube.com/watch?v=11wVU4Q5tqc",
    },
    "hampton": {
        "program": "star_hampton_hybrid",
        "category": "home",
        "button": "Хэмптон Лю",
        "title": "Хэмптон Лю · домашняя база",
        "role": "Автор Hybrid Calisthenics",
        "bio": "Хэмптон Лю — автор Hybrid Calisthenics, проекта о тренировках с собственным весом. Он показывает последовательности упражнений: от доступных вариантов к более сложным, когда выполнены условия текущей ступени. В его подходе облегчённое движение — нормальный способ учиться, а не повод стесняться. Бот использует мотивы Hybrid Routine и собственный каталог замен. Это версия для нашего дневника; полный маршрут прогрессий остаётся в оригинальном материале.",
        "profile": "https://www.hybridcalisthenics.com/about/",
        "description": "По мотивам Hybrid Routine: отжимание, тяга, движение для ног и мост. Тяга резинки и жим плеч добавлены нами, потому что в каталоге пока нет подтягиваний и упражнений для корпуса.",
        "source": "https://www.hybridcalisthenics.com/routine",
    },
    "heria": {
        "program": "star_heria_fullbody",
        "category": "home",
        "button": "Крис Херия",
        "title": "Крис Херия · всё тело",
        "role": "Автор тренировок THENX",
        "bio": "Крис Херия — автор тренировок по калистенике и создатель проектов, связанных с упражнениями с собственным весом. В его видео можно найти как базовые комплексы, так и сложные силовые навыки. Здесь выбран материал для начинающих: он служит отправной точкой для доступной тренировки всего тела. Сложные элементы из показательных роликов в наш план не переносятся. Каталог бота, место занятий и твои ограничения определяют, какие движения будут в списке.",
        "profile": "https://www.youtube.com/@CHRISHERIA",
        "description": "По мотивам его тренировки всего тела для начинающих. Отжимание, тяга, ноги и плечи собраны из доступных упражнений бота; интервальный формат видео заменён подходами по анкете.",
        "source": "https://www.youtube.com/watch?v=NPK0DLP4_r8",
    },
    "madfit": {
        "program": "star_madfit_dumbbells",
        "category": "home",
        "button": "MadFit · гантели",
        "title": "MadFit · всё тело",
        "role": "Тренер и автор MadFit",
        "bio": "Мэдди Лимбурнер — автор MadFit, проекта с домашними тренировками и комплексами с гантелями. Её занятия удобно использовать как понятный формат «открыл и тренируешься»: движения собраны в последовательность и сопровождаются демонстрацией. Для бота выбран силовой комплекс всего тела, а интервальная подача заменена записью отдельных подходов. Наш вариант помогает вести дневник и сохранять результаты; он не является точной копией полной программы MadFit.",
        "profile": "https://maddielymburner.co/",
        "description": "По мотивам силовой тренировки MadFit с гантелями: ноги, тяга, жимы и руки. Упражнения каталога и число подходов подобраны под анкету; это не точная копия видео.",
        "source": "https://www.youtube.com/watch?v=Fihj6SW1V3Q",
    },
}

GOAL_NAMES = {"strength": "сила", "muscle": "мышцы", "health": "здоровье"}


async def celebrity_action(store, content, message, uid, state, action):
    if action == "star:list":
        await state.clear()
        await message.answer(
            screen(
                "⭐ Тренировки известных людей",
                "Планы по мотивам опубликованных тренировок актёров и фитнес-тренеров. Где хочешь заниматься?",
                "<i>Число подходов и повторы зависят от твоей анкеты. Это наши программы с опорой на открытые источники, а не точные личные планы знаменитостей.</i>",
            ),
            reply_markup=keyboard(
                [[("🏠 Дома", "star:category:home")], [("🏋️ В зале", "star:category:gym")], home_button()]
            ),
        )
        return
    if action.startswith("star:category:"):
        category = action.removeprefix("star:category:")
        if category not in {"home", "gym"}:
            raise ValueError("Выбери место занятий заново.")
        await message.answer(
            screen(
                "🏠 Дома" if category == "home" else "🏋️ В зале",
                "Выбери человека. План покажет доступные упражнения с учётом анкеты.",
            ),
            reply_markup=keyboard(
                [
                    [(item["button"], "star:show:" + key)]
                    for key, item in WORKOUTS.items()
                    if item["category"] == category
                ]
                + [[("← Категории", "star:list")], home_button()]
            ),
        )
        return
    if store.active(uid):
        raise ValueError("Сначала заверши текущую тренировку.")
    if action.startswith("star:start:"):
        data = await state.get_data()
        if await state.get_state() != Flow.today.state or action != data.get("star_start"):
            raise ValueError("Эта кнопка устарела. Открой тренировку заново.")
        key = data["star_program"]
        user = store.user(uid)
        program = content.adapt(content.programs[key], user)
        exercises, skipped = select_program(program, content.exercises, user["location"], set(user["pain"]))
        if len(exercises) < 4 or [ex["id"] for ex in exercises] != data["star_exercises"]:
            raise ValueError("Место или ограничения изменились. Выбери тренировку заново.")
        store.start_workout(uid, key)
        await training(store, content, message, uid, state)
        return
    parts = action.split(":")
    if len(parts) != 3 or parts[:2] != ["star", "show"] or parts[2] not in WORKOUTS:
        raise ValueError("Открой раздел «Тренировки известных людей» заново.")
    item = WORKOUTS[parts[2]]
    user = store.user(uid)
    program = content.adapt(content.programs[item["program"]], user)
    exercises, skipped = select_program(program, content.exercises, user["location"], set(user["pain"]))
    intro = [item["bio"], f'<a href="{item["profile"]}">Подробнее о человеке</a>']
    await message.answer(screen(item["title"], *intro))
    if len(exercises) < 4:
        await message.answer(
            screen(
                item["title"],
                "С выбранным местом или отмеченными ограничениями осталось меньше четырёх упражнений.",
                "Попробуй другой вариант или обычную тренировку.",
            ),
            reply_markup=keyboard([[("← Все варианты", "star:list")], home_button()]),
        )
        return
    token = "star:start:" + secrets.token_hex(8)
    await state.set_state(Flow.today)
    await state.set_data(
        {
            "star_program": item["program"],
            "star_key": parts[2],
            "star_start": token,
            "star_exercises": [ex["id"] for ex in exercises],
        }
    )
    lines = [
        item["description"],
        f"<b>Под твою анкету:</b> {EXPERIENCE_NAMES[user['experience']]} · "
        f"цель — {GOAL_NAMES[user['goal']]} · {len(exercises)} упражнений · "
        f"{sum(ex['sets'] for ex in exercises)} подходов.",
        "\n".join(f"• {ex['name']} · <b>{ex['sets']} × {ex['reps']}</b>" for ex in exercises),
        "Перед началом открой разминку. Выбирай нагрузку, с которой сохраняется техника.",
    ]
    if skipped:
        lines.append("🩹 Пропущено по анкете: " + ", ".join(GROUP_NAMES[group] for group in skipped) + ".")
    lines.append(
        f"<i>План составлен по мотивам источника и адаптирован под анкету.</i>\n"
        f'<a href="{item["source"]}">Исходная тренировка</a>'
    )
    await message.answer(
        screen(item["title"], *lines),
        reply_markup=keyboard(
            [
                [("🤸 Разминка", "warm:guide:star:" + parts[2])],
                [("▶ Начать тренировку", token)],
                [("← Категории", "star:list")],
                home_button(),
            ]
        ),
    )
