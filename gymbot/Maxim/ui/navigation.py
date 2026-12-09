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


async def menu(store, content, message, uid, state):
    await state.clear()
    text = screen(
        "🏋️ GymBro Bot",
        rank_text(store.completed_count(uid)),
        content.say("menu"),
    )
    rows = [
        [("🏋️ Тренировки", "nav:workouts")],
        [("📈 Мои результаты", "nav:results")],
        [("📚 Знания и питание", "nav:knowledge")],
        [("👥 Сообщество", "nav:community")],
        [("⚙️ Настройки", "nav:settings")],
        [("👨‍💻 Авторы", "about:list")],
    ]
    if store.active(uid):
        rows.insert(0, [("⚡ Записать подход", "nav:train")])
    await message.answer(text, reply_markup=keyboard(rows))


async def menu_section(store, message, uid, page):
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
    title = sections[page][0]
    description = sections[page][1]
    rows = sections[page][2]
    await message.answer(screen(title, description), reply_markup=keyboard(rows + [home_button()]))


async def quickstart(store, message, uid):
    goal = store.user(uid)["goal"]
    focus = {
        "strength": "Силовая цель: записывай подходы и сравнивай свои результаты.",
        "muscle": "Набор мышц: сочетай посильные тренировки, еду и восстановление.",
        "health": "Поддержание формы: посильные регулярные занятия и внимание к самочувствию.",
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
            f"<b>Профиль</b>\nВес тела: <b>{user['weight']:g} кг</b>",
            f"Уровень нагрузки: <b>{EXPERIENCE_NAMES[user['experience']]}</b>",
            f"<b>Расписание</b>\nДни: {', '.join(WEEKDAYS[i] for i in user['weekdays'])}\n"
            f"Время: <b>{user['reminder_time']}</b> · {escape(user['timezone'])}",
            f"🔔 Напоминания: <b>{'включены' if user['reminders'] else 'выключены'}</b>",
            "<i>Изменение недельной цели применяется со следующей недели.</i>",
        ),
        reply_markup=keyboard(
            [
                [("Вес тела", "settings:weight")],
                [("💪 Уровень нагрузки", "level:menu")],
                [("Дни недели", "settings:weekdays"), ("Время", "settings:time")],
                [("Часовой пояс", "settings:timezone"), ("Вкл/выкл напоминания", "settings:toggle")],
                [("Удалить профиль", "settings:delete")],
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


async def delete_screen(message, state):
    token = secrets.token_hex(12)
    await state.set_state(Flow.setting)
    await state.set_data({"setting": "delete", "delete_token": token})
    await message.answer(
        screen(
            "🗑 Удаление профиля",
            "Будут удалены анкета, подходы, цели и история.",
            "<b>Это действие нельзя отменить.</b>",
        ),
        reply_markup=keyboard([[("Удалить всё", "delete_confirm:" + token)], home_button()]),
    )


async def help_screen(store, content, message, uid):
    await message.answer(
        "<b>❓ Как пользоваться ботом</b>\n\n" + content.say("help") + "\n\n"
        "<b>Три шага</b>\n1. Открой тренировку и упражнение.\n2. Отправь вес и повторы одним сообщением, например 60 10. Для упражнения без веса пришли только повторы.\n"
        "3. Заверши тренировку и отметь самочувствие.\n\n"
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
