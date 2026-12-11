from __future__ import annotations

import secrets
from html import escape

from gymbot.robert.content import EXPERIENCE_NAMES

from .common import (
    POINTS_PER_RANK,
    POINTS_PER_WORKOUT,
    WEEKDAYS,
    Flow,
    home_button,
    keyboard,
    rank_text,
    screen,
)


async def menu(store, content, message, uid, state): # показывает меню
    await state.clear()
    text = screen(
        "🏋️ GymBro Bot",
        rank_text(store.completed_count(uid)), #считаем ранг
        content.say("menu"), #готовый текст приветствия, say (content.py)
    )
    rows = [
        [("🏋️ Тренировки", "nav:workouts")],
        [("📈 Мои результаты", "nav:results")],
        [("📚 Знания и питание", "nav:knowledge")],
        [("👥 Сообщество", "nav:community")],
        [("⚙️ Настройки", "nav:settings")],
        [("👨‍💻 Авторы", "about:list")],
    ]
    if store.active(uid): # если есть открытая тренировка должно быть меню - записать подход
        rows.insert(0, [("⚡ Записать подход", "nav:train")]) #вставляем на первое место
    await message.answer(text, reply_markup=keyboard(rows))


async def menu_section(store, message, uid, check): # открывает нужную секцию по ключу
    sections = {
        "workouts": (
            "🏋️ Тренировки",
            "Выбери тренировку, настрой уровень нагрузки или попробуй программу по мотивам известных атлетов.",
            [
                [("▶ Продолжить тренировку" if store.active(uid) else "▶ Начать тренировку", "nav:train")],
                [("🎰 Рандомная тренировка", "today:menu")],
                [("💪 Уровень нагрузки", "level:menu")],
                [("⭐ Тренировки звёзд", "star:list")],
                [("🤸 Разминка", "warm:guide")],
                [("🩹 Ограничения", "nav:pain")],
            ],
        ),
        "results": (
            "📈 Мои результаты",
            "Здесь твои цели, история и награды.",
            [
                [("📋 Итог занятия", "nav:summary")],
                [("🎯 Мои цели", "target:list")],
                [("📈 Прогресс", "nav:progress")],
                [("🏅 Ранги", "nav:ranks")],
            ],
        ),
        "knowledge": (
            "📚 Знания и питание",
            "Короткие гайды, техника упражнений и советы с источниками.",
            [
                [("🧭 С чего начать", "nav:quickstart")],
                [("📚 Гайды", "guide:list")],
                [("📡 Спортивные каналы", "channels:list")],
                [("🏋️ Упражнения", "nav:library")],
                [("🥗 Питание", "food:topics")],
                [("❓ Помощь", "nav:help")],
            ],
        ),
        "community": (
            "👥 Сообщество",
            "Тренируйся вместе с друзьями и смотри общий рейтинг.",
            [
                [("👥 Друзья", "friend:list:0")],
                [("🏆 Лидерборд", "board:menu")],
            ],
        ),
    }
    title = sections[check][0]
    description = sections[check][1]
    rows = sections[check][2]
    text = screen(title, description) #объединяем
    back = home_button()
    all = rows + [back]
    markup = keyboard(all)
    await message.answer(text, reply_markup=markup)


async def quickstart(store, message, uid): # советы с учетом цели профиля
    goal = store.user(uid)["goal"]
    fa = {
        "strength": "Силовая цель: записывай подходы и сравнивай свои результаты.",
        "muscle": "Набор мышц: сочетай посильные тренировки, еду и восстановление.",
        "health": "Поддержание формы: посильные регулярные занятия и внимание к самочувствию.",
    }[goal] # в зависимости от [goal] записываем значение в fa
    title = "🧭 С чего начать"

    steps = (
        "<b>1.</b> Открой тренировку и выбери посильный вариант.\n"
        "<b>2.</b> Записывай подходы, чтобы видеть изменения.\n"
        "<b>3.</b> Загляни в питание и технику, когда появится вопрос."
    )

    text = screen(title, fa, steps)

    rows = [
        [("🏋️ К тренировкам", "nav:workouts")],
        [("🥗 О питании", "food:topics")],
        [("← К знаниям", "nav:knowledge")],
        home_button(),
    ]

    markup = keyboard(rows)
    await message.answer(text, reply_markup=markup)


async def settings(store, message, uid): # для редактирования данных в настройках
    user = store.user(uid)

    weight = user["weight"]
    profile_text = f"<b>Профиль</b>\nВес тела: <b>{weight:g} кг</b>"

    experience = user["experience"]
    level = EXPERIENCE_NAMES[experience]
    level_text = f"Уровень нагрузки: <b>{level}</b>"

    dni_nedeli  = []
    for day in user["weekdays"]:
        day_name = WEEKDAYS[day]
        dni_nedeli.append(day_name)

    days = ", ".join(dni_nedeli)
    reminder_time = user["reminder_time"]
    timezone = escape(user["timezone"])

    raspisanie = (
        f"<b>Расписание</b>\nДни: {days}\n"
        f"Время: <b>{reminder_time}</b> · {timezone}"
    )

    if user["reminders"]:
        reminder_status = "включены"
    else:
        reminder_status = "выключены"

    reminder_text = f"🔔 Напоминания: <b>{reminder_status}</b>"
    note = "<i>Изменение недельной цели применяется со следующей недели.</i>"

    text = screen(
        "⚙️ Настройки",
        profile_text,
        level_text,
        raspisanie,
        reminder_text,
        note,
    )

    rows = [
        [("Вес тела", "settings:weight")],
        [("💪 Уровень нагрузки", "level:menu")],
        [("Дни недели", "settings:weekdays"), ("Время", "settings:time")],
        [("Часовой пояс", "settings:timezone"), ("Вкл/выкл напоминания", "settings:toggle")],
        [("Удалить профиль", "settings:delete")],
        home_button(),
    ]

    markup = keyboard(rows)
    await message.answer(text, reply_markup=markup)


async def weekday_screen(message, state): # выбор дней недели
    data = await state.get_data() # какое расписание сейчас
    days = data["weekdays"]

    rows = []
    for day_index, day_name in enumerate(WEEKDAYS): # enumerate - номер и название каждой записи
        a = day_name
        if day_index in days:
            a = "✓ " + day_name

        action = f"day:{day_index}"
        button = (a, action)
        row = [button]
        rows.append(row)

    save = ("Сохранить расписание", "days_done")
    save_row = [save]
    rows.append(save_row)

    back_row = home_button()
    rows.append(back_row)

    title = "🗓 Дни тренировок"
    instruction = "Выбери от 1 до 7 дней."
    note = "Число выбранных дней станет недельной целью."
    text = screen(title, instruction, note)

    markup = keyboard(rows)
    await message.answer(text, reply_markup=markup)


async def delete_screen(message, state): # удаление профиля
    await state.clear()

    yes_button = ("Да, удалить", "delete_profile")
    back_button = ("← Настройки", "nav:settings")
    rows = [[yes_button], [back_button]]
    markup = keyboard(rows)

    title = "Удалить профиль?"
    warning = "Профиль и связанные записи будут удалены."
    text = screen(title, warning)

    await message.answer(text, reply_markup=markup)


async def help_screen(store, content, message, uid):
    await message.answer(
        "<b>❓ Как пользоваться ботом</b>\n\n" + content.say("help") + "\n\n"
        "<b>Три шага</b>\n1. Открой тренировку и упражнение.\n2. Отправь вес и повторы одним сообщением, например 60 10. Для упражнения без веса пришли только повторы.\n"
        "3. Заверши тренировку и посмотри итог.\n\n"
        "<b>💪 Расчёт силы</b>\n1RM — расчётная оценка, не задание поднять максимум. "
        "Эпли: вес × (1 + повторы/30). Бржицки: вес × 36/(37 − повторы). "
        "При одном повторе обе оценки равны весу. Основная шкала — Эпли, 1–12 повторов.\n\n"
        f"<b>Ранг</b>\n+{POINTS_PER_WORKOUT} очков за тренировку. Каждые {POINTS_PER_RANK} очков дают новый ранг.\n\n"
        "<b>Команды</b>\n/menu — меню · /cancel — выйти из диалога\n/privacy — данные · /delete — удаление.",
        reply_markup=keyboard([home_button()]),
    )


async def metrics_screen(message):
    await message.answer(
        "<b>📐 Как считаются показатели</b>\n\n"
        "<b>Объём</b> — сумма (вес × повторы) по подходам одного упражнения. "
        "Например, 50 кг × 8 и 55 кг × 8 дают 840 кг·повт. "
        "Без внешнего веса сравниваем общее число повторений.\n\n"
        "<b>1RM</b> — оценка веса на один повтор. По Эпли: вес × (1 + повторы / 30). "
        "По Бржицки: вес × 36 / (37 − повторы). Для одного повтора оценка равна введённому весу. "
        "Пример для 60 кг × 8: 76 кг по Эпли, около 74,5 кг по Бржицки. "
        "Оценку считаем при 1–12 повторах с внешним весом.",
        reply_markup=keyboard([home_button()]),
    )
