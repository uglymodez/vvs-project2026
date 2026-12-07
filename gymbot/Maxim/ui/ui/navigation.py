from __future__ import annotations

import secrets
from html import escape

from gymbot.gleb.core import leaderboard
from gymbot.robert.content import COACH_NAMES, format_workout_number

from .common import WEEKDAYS, Flow, home_button, keyboard, say, screen
from .targets import set_label


async def menu(store, content, message, uid, state):
    await state.clear()
    user = store.user(uid)
    streak = store.sync_streak(uid)
    text = screen(
        "🏋️ GymBro Bot",
        f"Твой тренер: <b>{COACH_NAMES[user['coach']]}</b>\n{say(store, content, uid, 'menu')}",
        f"🎯 Неделя: <b>{streak['progress']}/{streak['target']}</b>\n"
        f"🔥 Серия: <b>{streak['streak']} нед.</b>\n"
        f"⭐ Очки: <b>{user['points']}</b> · ❄️ Заморозки: <b>{streak['freezes']}</b>",
        "Выбери раздел 👇",
    )
    rows = [
        [("🏋️ Тренировки", "nav:workouts")],
        [("📈 Мои результаты", "nav:results")],
        [("📚 Знания и питание", "nav:knowledge")],
        [("👥 Сообщество", "nav:community")],
        [("⚙️ Настройки", "nav:settings")],
    ]
    await message.answer(text, reply_markup=keyboard(rows))


async def menu_section(store, message, uid, page):
    sections = {
        "workouts": (
            "🏋️ Тренировки",
            "Выбери обычную тренировку, случайный вариант или программу по мотивам известных атлетов.",
            [
                [("▶ Продолжить тренировку" if store.active(uid) else "▶ Начать тренировку", "nav:train")],
                [("🎲 Случайная тренировка", "today:pick")],
                [("⭐ Тренировки звёзд", "star:list")],
                [("🤸 Разминка", "warm:guide")],
                [("🗓 Мой план и рацион", "plans:menu")],
                [("🩹 Ограничения", "nav:pain")],
            ],
        ),
        "results": (
            "📈 Мои результаты",
            "Здесь твои цели, история и награды.",
            [
                [("📋 Итог занятия", "nav:summary")],
                [("🎯 Мои цели", "target:list")],
                [("🗓 Моя неделя", "week:current")],
                [("📈 Прогресс", "nav:progress")],
                [("🏅 Ранги", "nav:ranks")],
                [("🏆 Достижения", "nav:achievements")],
            ],
        ),
        "knowledge": (
            "📚 Знания и питание",
            "Короткие гайды, техника упражнений и советы с источниками.",
            [
                [("🧭 С чего начать", "nav:quickstart")],
                [("📚 Упражнения", "nav:library")],
                [("🧠 Проверь технику", "skill:menu")],
                [("🥗 Питание", "food:topics")],
                [("💊 Спортпит", "supp:menu")],
                [("❓ Помощь", "nav:help")],
            ],
        ),
        "community": (
            "👥 Сообщество",
            "Тренируйся вместе с друзьями и смотри общий рейтинг.",
            [
                [("👥 Друзья", "friend:list:0")],
                [("Мои компании", "co:list:0")],
                [("🏆 Лидерборд", "board:menu")],
            ],
        ),
    }
    title, description, rows = sections[page]
    await message.answer(screen(title, description), reply_markup=keyboard(rows + [home_button()]))


async def quickstart(store, message, uid):
    goal = store.user(uid)["goal"]
    focus = {
        "strength": "Силовая цель: записывай подходы и сравнивай свои результаты.",
        "muscle": "Набор мышц: сочетай посильные тренировки, еду и восстановление.",
        "health": "Привычка к движению: начни с удобного ритма и отслеживай самочувствие.",
    }[goal]
    await message.answer(
        screen(
            "🧭 С чего начать",
            focus,
            "<b>1.</b> Открой тренировку и выбери посильный вариант.\n"
            "<b>2.</b> Записывай подходы, чтобы видеть изменения.\n"
            "<b>3.</b> Загляни в питание и технику, когда появится вопрос.",
        ),
        reply_markup=keyboard(
            [
                [("🏋️ К тренировкам", "nav:workouts")],
                [("🥗 О питании", "food:topics")],
                [("🧠 Проверить технику", "skill:menu")],
                [("← К знаниям", "nav:knowledge")],
                home_button(),
            ]
        ),
    )


async def settings(store, message, uid):
    user = store.user(uid)
    await message.answer(
        screen(
            "⚙️ Настройки",
            f"<b>Профиль</b>\nТренер: {COACH_NAMES[user['coach']]}\nВес тела: <b>{user['weight']:g} кг</b>",
            f"<b>Расписание</b>\nДни: {', '.join(WEEKDAYS[i] for i in user['weekdays'])}\n"
            f"Время: <b>{user['reminder_time']}</b> · {escape(user['timezone'])}",
            f"🔔 Напоминания: <b>{'включены' if user['reminders'] else 'выключены'}</b>",
            "<i>Изменение недельной цели применяется со следующей недели.</i>",
        ),
        reply_markup=keyboard(
            [
                [("Сменить тренера", "settings:coach"), ("Вес тела", "settings:weight")],
                [("Дни недели", "settings:weekdays"), ("Время", "settings:time")],
                [("Часовой пояс", "settings:timezone"), ("Вкл/выкл напоминания", "settings:toggle")],
                [("📋 Мои данные", "settings:export"), ("Удалить профиль", "settings:delete")],
                home_button(),
            ]
        ),
    )


async def weekday_screen(message, state):
    chosen = (await state.get_data())["weekdays"]
    rows = [[(("✓ " if i in chosen else "") + name, f"day:{i}")] for i, name in enumerate(WEEKDAYS)]
    rows += [[("Сохранить расписание", "days_done")], home_button()]
    await message.answer(
        screen(
            "🗓 Дни тренировок",
            "Выбери от <b>1 до 7 дней</b>.",
            "Число выбранных дней станет недельной целью.",
        ),
        reply_markup=keyboard(rows),
    )


async def my_data(store, content, message, uid):
    user = store.user(uid)
    blocks = [
        f"Рост: {format_workout_number(user['height'])} см\nВес: {format_workout_number(user['weight'])} кг"
    ]
    sets = []
    singles = []
    for key, exercise in content.exercises.items():
        name = escape(exercise["name"])
        best = store.best_completed_set(uid, key)
        if best:
            sets.append(f"{name} — {set_label(best['weight'], best['reps'])}")
        if exercise["ranked"]:
            single = leaderboard.single(store, uid, key)
            if single:
                singles.append(f"{name} — {format_workout_number(single['weight'])} кг")

    if sets:
        blocks.append("<b>Лучшие подходы из завершённых тренировок</b>\n" + "\n".join(sets))
    if singles:
        blocks.append("<b>Твои максимумы на один повтор, указанные вручную</b>\n" + "\n".join(singles))
    if not sets and not singles:
        blocks.append("Силовых результатов пока нет. Запиши подход и заверши тренировку.")
    await message.answer(
        screen("📋 Мои данные", *blocks),
        reply_markup=keyboard([[("← Настройки", "nav:settings")]]),
    )


async def delete_screen(message, state):
    token = secrets.token_hex(12)
    await state.set_state(Flow.setting)
    await state.set_data({"setting": "delete", "delete_token": token})
    await message.answer(
        screen(
            "🗑 Удаление профиля",
            "Будут удалены анкета, подходы, достижения, цели и история.",
            "<b>Это действие нельзя отменить.</b>",
        ),
        reply_markup=keyboard([[("Удалить всё", "delete_confirm:" + token)], home_button()]),
    )


async def help_screen(store, content, message, uid):
    await message.answer(
        "<b>❓ Как пользоваться ботом</b>\n\n" + say(store, content, uid, "help") + "\n\n"
        "<b>Три шага</b>\n1. Открой тренировку и упражнение.\n2. Укажи вес и повторы, сохрани подход.\n"
        "3. Заверши тренировку и отметь самочувствие.\n\n"
        "<b>💪 Расчёт силы</b>\n1RM — расчётная оценка, не задание поднять максимум. "
        "Эпли: вес × (1 + повторы/30). Бржицки: вес × 36/(37 − повторы). "
        "При одном повторе обе оценки равны весу. Основная шкала — Эпли, 1–12 повторов.\n\n"
        "<b>🏅 Ранги и регулярность</b>\nРанг группы — лучший ранг её упражнений по собственным порогам. Общий — минимальный "
        "из пяти групп, когда все измерены. Очки (+1 за подход, +10 за первый завершённый сеанс дня) "
        "на силу не влияют. Серия — недели с выполненной целью по разным дням. "
        "Одна автоматическая заморозка сохраняет начатую серию при пропуске недели.\n\n"
        "<b>Команды</b>\n/menu — меню · /cancel — выйти из диалога\n/privacy — данные · /export — мои показатели · /delete — удаление.",
        reply_markup=keyboard([home_button()]),
    )


async def metrics_screen(message, content):
    bronze = format_workout_number(content.thresholds["bench"][0])
    await message.answer(
        "<b>📐 Как считаются показатели</b>\n\n"
        "<b>Объём</b> — сумма (вес × повторы) по подходам одного упражнения. "
        "Например, 50 кг × 8 и 55 кг × 8 дают 840 кг·повт. "
        "Без внешнего веса сравниваем общее число повторений.\n\n"
        "<b>1RM</b> — оценка веса на один повтор. По Эпли: вес × (1 + повторы / 30). "
        "По Бржицки: вес × 36 / (37 − повторы). Для одного повтора оценка равна введённому весу. "
        "Пример для 60 кг × 8: 76 кг по Эпли, около 74,5 кг по Бржицки. "
        "Оценку считаем при 1–12 повторах с внешним весом.\n\n"
        "<b>Игровой ранг</b> — лучший результат по Эпли относительно веса тела на дату подхода. "
        f"Например, для жима Бронза начинается с {bronze} веса тела. "
        "У каждого упражнения свои пороги. Ранг группы — лучший из её упражнений, "
        "а общий — самый низкий из пяти групп, когда по всем уже есть данные.",
        reply_markup=keyboard([home_button()]),
    )
