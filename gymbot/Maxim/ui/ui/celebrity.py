"""Workout plans inspired by public sessions and adapted to the user's profile."""

import secrets
from pathlib import Path

from aiogram.types import BufferedInputFile

from gymbot.gleb.core import select_program
from gymbot.robert.content import GROUP_NAMES

from .common import Flow, home_button, keyboard, screen
from .workout import training

PORTRAITS = Path(__file__).resolve().parents[2] / "robert" / "portraits"

WORKOUTS = {
    "foundation": {
        "program": "star_arnold_foundation",
        "category": "home",
        "button": "Арнольд · новичок",
        "title": "Арнольд · база для новичка",
        "role": "Бодибилдер и актёр",
        "photo": "arnold.jpg",
        "photo_credit": "State of California · Public domain",
        "photo_source": "https://commons.wikimedia.org/wiki/File:Arnold_Schwarzenegger_portrait.jpg",
        "bio": "Арнольд Шварценеггер — бывший профессиональный бодибилдер и актёр. Его Pump Club публикует доступные планы тренировок.",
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
        "photo": "arnold.jpg",
        "photo_credit": "State of California · Public domain",
        "photo_source": "https://commons.wikimedia.org/wiki/File:Arnold_Schwarzenegger_portrait.jpg",
        "bio": "Арнольд Шварценеггер — бывший профессиональный бодибилдер и актёр. Его Pump Club публикует доступные планы тренировок.",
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
        "photo": "hemsworth.jpg",
        "photo_credit": "Mario A. P. · CC BY-SA 2.0",
        "photo_source": "https://commons.wikimedia.org/wiki/File:Chris_Hemsworth_2018.jpg",
        "bio": "Крис Хемсворт — австралийский актёр, известный ролью Тора. Он создал фитнес-платформу Centr вместе с тренерами и специалистами.",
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
        "photo": "girvan.jpg",
        "photo_credit": "carolinegirvan.com",
        "photo_source": "https://carolinegirvan.com/",
        "bio": "Кэролайн Гирван создаёт тренировки с гантелями и собственным весом. Её серия EPIC Heat сочетает силовые упражнения и круговой формат.",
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
        "photo": "nippard.jpg",
        "photo_credit": "Rashaun R · CC0",
        "photo_source": "https://commons.wikimedia.org/wiki/File:Jeff_Nippard_2019.png",
        "bio": "Джефф Ниппард — бодибилдер и автор материалов о силовых тренировках. В своих программах он объясняет, как выбирать упражнения и нагрузку.",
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
        "photo": "rock.jpg",
        "photo_credit": "Harald Krichel · CC BY-SA 4.0",
        "photo_source": "https://commons.wikimedia.org/wiki/File:Dwayne_Johnson-1764.jpg",
        "bio": "Дуэйн «Скала» Джонсон — актёр и бывший рестлер WWE. Для роли Геркулеса его силовую программу составлял тренер Дэйв Риенци.",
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
        "photo": "wicks.jpg",
        "photo_credit": "Duk3L1xon · CC BY-SA 4.0",
        "photo_source": "https://commons.wikimedia.org/wiki/File:Joe_Wicks_at_SXSW_London_June_2025_(cropped).jpg",
        "bio": "Джо Уикс — британский фитнес-тренер, автор The Body Coach и ведущий домашних тренировок для широкой аудитории.",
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
        "photo": "hampton.jpg",
        "photo_credit": "Hampton Liu · CC BY-SA 4.0",
        "photo_source": "https://commons.wikimedia.org/wiki/File:Hybrid_Calisthenics_CEO,_Hampton_Liu.jpg",
        "bio": "Хэмптон Лю — автор Hybrid Calisthenics. Он показывает, как осваивать упражнения с собственным весом постепенно.",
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
        "photo": None,
        "bio": "Крис Херия — тренер по калистенике и автор тренировок THENX. Его занятия рассчитаны в том числе на домашний формат.",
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
        "photo": None,
        "bio": "Мэдди Лимбурнер создаёт домашние занятия под именем MadFit. В её программах есть силовые тренировки с гантелями.",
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
    if item["photo"]:
        intro.append(f'<a href="{item["photo_source"]}">Фото: {item["photo_credit"]}</a>')
        await message.answer_photo(
            BufferedInputFile((PORTRAITS / item["photo"]).read_bytes(), filename=item["photo"]),
            caption=screen(item["title"], *intro),
        )
    else:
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
        f"<b>Под твою анкету:</b> {'новичок' if user['experience'] == 'new' else 'есть опыт'} · "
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
