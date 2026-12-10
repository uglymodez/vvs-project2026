from __future__ import annotations

from gymbot.gleb.core.restrictions import INDIVIDUAL_PLAN_NOTICE, requires_individual_plan
from gymbot.robert.content import EXPERIENCE_NAMES, PAIN_NAMES

from .common import Flow, home_button, keyboard, screen

onboarding_options = {
    "sex": [("male", "🧔🏻‍♂️ Мужской"), ("female", "👩🏻‍🦱 Женский")],
    "experience": list(EXPERIENCE_NAMES.items()),
    "location": [("gym", "🏋️ В зале"), ("home", "🏠 Дома")],
    "days": [("1", "🐢 1 день 🐢"), ("2", "🐘 2 дня 🐘"), ("3", "🦍 3 дня 🦍"), ("4", "🦏 4 дня 🦏")],
    "goal": [
        ("strength", "🏋️ Увеличить рабочие веса"),
        ("muscle", "💪 Набрать мышечную массу"),
        ("health", "🌿 Поддерживать форму"),
    ],
}
onboarding_order = ["sex", "experience", "location", "days", "pain", "goal", "weight", "height"]
onboarding_titles = {
    "sex": "👤 Твоя анкета",
    "experience": "💪 Уровень нагрузки",
    "location": "📍 Место тренировок",
    "days": "🗓 Твой ритм",
    "goal": "🎯 Твоя цель",
    "weight": "⚖️ Вес тела",
    "height": "📏 Рост",
}


async def onboarding_question(content, message, state, step):
    await state.set_state(Flow.onboarding)
    await state.update_data(step=step)
    if step == "pain":
        await state.set_state(Flow.pain)
        await state.update_data(pain=[], pain_context="onboarding")
        await pain_screen(content, message, state)
        return
    options = onboarding_options.get(step, [])
    rows = [[(label, value)] for value, label in options]
    if step in {"sex", "location"}:
        rows = [[(label, value) for value, label in options]]
    await message.answer(
        screen(
            onboarding_titles[step],
            f"<i>Анкета · шаг {onboarding_order.index(step) + 1} из {len(onboarding_order)}</i>",
            content.say(step),
            "<b>Увеличить рабочие веса</b> — приоритет: результат в упражнениях; план на 6–8 повторов.\n\n"
            "<b>Набрать мышечную массу</b> — приоритет: развитие мышц; план на 8–12 повторов.\n\n"
            "<b>Поддерживать форму</b> — регулярные посильные занятия; план на 10–12 повторов.\n\n"
            "<i>Сила и рост мышц связаны. Выбираем главный приоритет, а не взаимоисключающие цели. "
            "Диапазоны — настройка готового плана бота, не строгие границы результата.</i>"
            if step == "goal"
            else "",
            "Это выбранный тобой уровень нагрузки: 2, 3 или 4 подхода в стандартных программах. "
            "Если начинаешь, выбирай начальный. Позже его можно сменить в настройках."
            if step == "experience"
            else "",
        ),
        reply_markup=keyboard(rows) if rows else None,
    )


async def pain_screen(content, message, state):
    data = await state.get_data()
    chosen = data.get("pain", [])
    buttons = [
        (("✓ " if key in chosen else "") + name, f"pain:toggle:{key}") for key, name in PAIN_NAMES.items()
    ]
    rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
    rows += [[("👌 Ничего не болит", "pain:none")], [("✅ Готово", "pain:done")]]
    if data["pain_context"] != "onboarding":
        rows += [home_button()]
    await message.answer(
        screen(
            "🩹 Ограничения нагрузки",
            "<i>Анкета · шаг 5 из 8</i>"
            if data["pain_context"] == "onboarding"
            else "Выбери зоны, которые нужно учитывать.",
            content.say("pain"),
            "Можно выбрать несколько пунктов. «Ничего не болит» очищает выбор; «Готово» сохраняет его. "
            "Учитывай и ограничения врача, даже если сейчас нет боли.",
            "Выбрано: <b>" + ", ".join(PAIN_NAMES[key] for key in chosen) + "</b>"
            if chosen
            else "Ограничения не выбраны.",
            INDIVIDUAL_PLAN_NOTICE if requires_individual_plan(chosen) else "",
            "<i>Это фильтр нагрузки, не диагностика. Если появилась боль, останови упражнение. "
            "Стойкую или острую боль обсуди с врачом. Снятие отметки не означает разрешение на нагрузку.</i>",
        ),
        reply_markup=keyboard(rows),
    )
