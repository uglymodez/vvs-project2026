"""Личный план использует обычный дневник тренировок и расписание профиля."""

import re

from .common import WEEKDAYS, Flow, home_button, keyboard, screen


async def overview(store, content, message, uid, state):
    await state.clear()
    user = store.user(uid)
    lines = ["<b>🗓 Мой план и рацион</b>\n", "<b>🏋️ Тренировка</b>"]
    entries = store.personal_plan(uid)
    for item in entries:
        name = content.exercises[item["exercise"]]["name"]
        lines.append(f"• {name} · <b>{item['sets']} × {item['reps']}</b>")
    if not entries:
        lines.append("Тренировки по стандартной программе A/B.")
    days = ", ".join(WEEKDAYS[i] for i in user["weekdays"])
    lines.append(f"\n⏰ {days} · <b>{user['reminder_time']}</b>\n")
    meal = store.meal_plan(uid)
    if meal:
        lines.append(content.meal_text(meal["diet"]))
        lines.append(f"\n🔔 Рацион каждый день в <b>{meal['reminder_time']}</b>.")
    else:
        lines.append("Рацион пока не выбран.")
    status = "включены" if user["reminders"] else "выключены"
    lines.append(f"\nНапоминания <b>{status}</b> · {user['timezone']}")
    rows = [
        [("Составить тренировку", "plans:edit"), ("Вернуть A/B", "plans:reset")],
        [("Выбрать рацион", "plans:diets"), ("Убрать рацион", "plans:clear")],
        [("Расписание и уведомления", "nav:settings")],
        home_button(),
    ]
    await message.answer("\n".join(lines), reply_markup=keyboard(rows))


async def choose(store, content, message, uid, state, action):
    if action == "plans:edit":
        if store.active(uid):
            raise ValueError("Сначала заверши текущую тренировку.")
        user = store.user(uid)
        choices = [
            key
            for key, ex in content.exercises.items()
            if user["location"] in ex["locations"] and not set(user["pain"]).intersection(ex["loads"])
        ]
        if not choices:
            raise ValueError("По текущим ограничениям нет доступных упражнений.")
        await state.set_state(Flow.edit_plan)
        await state.set_data({"choices": choices})
        names = [f"{i}. {content.exercises[key]['name']}" for i, key in enumerate(choices, 1)]
        await message.answer(
            screen(
                "✏️ Составь свою тренировку",
                "\n".join(names),
                "Пришли по строке на упражнение: <b>номер · подходы · повторы</b> через пробел.",
                "Пример: <code>1 3 8</code> — первое упражнение, 3 подхода по 8 повторов.\n/cancel — выйти.",
            )
        )
        return
    if action == "plans:diets":
        await state.clear()
        rows = [[(diet["name"], "plans:diet:" + key)] for key, diet in content.diets.items()]
        await message.answer(
            screen("🍽 Пример дневного меню", "Выбери подходящий вариант."),
            reply_markup=keyboard(rows + [home_button()]),
        )
        return
    if action.startswith("plans:diet:"):
        diet = action.split(":")[-1]
        if diet not in content.diets:
            raise ValueError("Выбери рацион из списка.")
        await state.set_state(Flow.meal_time)
        await state.set_data({"diet": diet})
        await message.answer(
            content.meal_text(diet) + "\n\nВ какое время напоминать каждый день? Введи ЧЧ:ММ, например 12:30."
        )
        return
    if action == "plans:clear":
        store.clear_meal_plan(uid)
    elif action == "plans:reset":
        store.save_personal_plan(uid, [])
    await overview(store, content, message, uid, state)


def parse_plan(text, choices):
    entries = []
    used = set()
    for line in text.strip().splitlines():
        numbers = line.split()
        if len(numbers) != 3 or not all(n.isascii() and n.isdecimal() and len(n) <= 2 for n in numbers):
            raise ValueError("В каждой строке нужны три числа, например 1 3 8.")
        index, sets, reps = map(int, numbers)
        if not 1 <= index <= len(choices) or not 1 <= sets <= 10 or not 1 <= reps <= 50:
            raise ValueError("Выбери номер из списка, 1–10 подходов и 1–50 повторов.")
        if index in used:
            raise ValueError("Укажи каждое упражнение один раз.")
        used.add(index)
        entries.append((choices[index - 1], sets, reps))
    if not entries:
        raise ValueError("Добавь хотя бы одно упражнение.")
    return entries


async def save_input(store, content, message, uid, state, current, data):
    text = (message.text or "").strip()
    if current == Flow.edit_plan.state:
        store.save_personal_plan(uid, parse_plan(text, data["choices"]))
    else:
        if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", text):
            raise ValueError("Введи время в формате ЧЧ:ММ, например 12:30.")
        store.save_meal_plan(uid, data["diet"], text)
    await overview(store, content, message, uid, state)
