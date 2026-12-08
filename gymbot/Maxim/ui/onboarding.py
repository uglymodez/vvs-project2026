from __future__ import annotations

from gymbot.robert.content import COACH_NAMES, PAIN_NAMES

from .common import Flow, home_button, keyboard, screen

quiz_options = {
    "coach": list(COACH_NAMES.items()),
    "sex": [("male", "Мужской"), ("female", "Женский"), ("skip", "Не указывать")],
    "experience": [("new", "Начинаю"), ("some", "Уже занимался")],
    "location": [("gym", "В зале"), ("home", "Дома")],
    "days": [("1", "1 день"), ("2", "2 дня"), ("3", "3 дня"), ("4", "4 дня")],
    "goal": [
        ("strength", "Стать сильнее"),
        ("muscle", "Набрать мышцы"),
        ("health", "Самочувствие и привычка"),
    ],
}
quiz_order = ["coach", "sex", "experience", "location", "days", "pain", "goal", "weight", "height"]
quiz_titles = {
    "coach": "👋 Выбери своего тренера",
    "sex": "👤 Твоя анкета",
    "experience": "🏋️ Опыт тренировок",
    "location": "📍 Место тренировок",
    "days": "🗓 Твой ритм",
    "goal": "🎯 Твоя цель",
    "weight": "⚖️ Вес тела",
    "height": "📏 Рост",
}


async def quiz_question(content, message, state, step):
    await state.set_state(Flow.quiz)
    await state.update_data(step=step)
    data = await state.get_data()
    coach = data.get("coach", "bro")
    if step == "pain":
        await state.set_state(Flow.pain)
        await state.update_data(pain=[], pain_context="quiz")
        await pain_screen(content, message, state, coach)
        return
    key = "welcome" if step == "coach" else step
    options = quiz_options.get(step, [])
    rows = [[(label, f"q:{step}:{value}")] for value, label in options]
    await message.answer(
        screen(
            quiz_titles[step],
            f"<i>Анкета · шаг {quiz_order.index(step) + 1} из {len(quiz_order)}</i>",
            content.say(coach, key),
        ),
        reply_markup=keyboard(rows) if rows else None,
    )


async def pain_screen(content, message, state, coach):
    data = await state.get_data()
    chosen = data.get("pain", [])
    rows = [
        [(("✓ " if key in chosen else "") + name, f"pain:toggle:{key}")] for key, name in PAIN_NAMES.items()
    ]
    rows += [[("Готово / ничего не болит", "pain:done")]]
    if data["pain_context"] != "quiz":
        rows += [home_button()]
    await message.answer(
        screen(
            "🩹 Ограничения нагрузки",
            "<i>Анкета · шаг 6 из 9</i>"
            if data["pain_context"] == "quiz"
            else "Выбери зоны, которые нужно учитывать.",
            content.say(coach, "pain"),
            "<i>Это фильтр нагрузки, не диагностика. Если появилась боль, останови упражнение. "
            "Стойкую или острую боль обсуди с врачом. Снятие отметки не означает разрешение на нагрузку.</i>",
        ),
        reply_markup=keyboard(rows),
    )
