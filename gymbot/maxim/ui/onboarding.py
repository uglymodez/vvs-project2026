from __future__ import annotations

from gymbot.gleb.core.restrictions import INDIVIDUAL_PLAN_NOTICE, requires_individual_plan
from gymbot.robert.content import EXPERIENCE_NAMES, PAIN_NAMES

from .common import Flow, home_button, keyboard, screen

onboarding_options = { # список вопросов анкеты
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
onboarding_order = ["sex", "experience", "location", "days", "pain", "goal", "weight", "height"] # последовательность вопросов
onboarding_titles = { # заголовки сообщений
    "sex": "👤 Твоя анкета",
    "experience": "💪 Уровень нагрузки",
    "location": "📍 Место тренировок",
    "days": "🗓 Твой ритм",
    "goal": "🎯 Твоя цель",
    "weight": "⚖️ Вес тела",
    "height": "📏 Рост",
}


async def onboarding_question(content, message, state, step):# анкета
    await state.set_state(Flow.onboarding) # диалог в режиме анкеты
    await state.update_data(step=step) # получаем шаг

    if step == "pain":
        await state.set_state(Flow.pain)
        await state.update_data(pain=[], pain_context="onboarding") # список ограничений пустой, добавляем туда
        await pain_screen(content, message, state) # экран ограничений
        return
    options = onboarding_options.get(step, []) # варианты ответа для текущего вопроса

    rows = []
     # формируем кнопку для текущего шага
    for value, label in options:
        button = (label, value)
        row = [button]
        rows.append(row)

    rows = []

    if step in {"sex", "location"}: # если у нас выбор пола или места тренировок добавляем в одну строку две кнопки
        row = []
        for value, label in options:
            button = (label, value)
            row.append(button)
        rows.append(row)
    else:
        for value, label in options:
            button = (label, value)
            rows.append([button])

    title = onboarding_titles[step] # формируем сообщение

    step_number = onboarding_order.index(step) + 1
    total_steps = len(onboarding_order)
    progress = f"Анкета · шаг {step_number} из {total_steps}"

    question = content.say(step) # say  у роберта, берет текст по ключу step
    explanation = ""

    if step == "goal":
        explanation = (
            "Увеличить рабочие веса — приоритет: результат в упражнениях; план на 6–8 повторов.\n\n"
            "Набрать мышечную массу — приоритет: развитие мышц; план на 8–12 повторов.\n\n"
            "Поддерживать форму — регулярные посильные занятия; план на 10–12 повторов.\n\n"
            "Сила и рост мышц связаны. Выбираем главный приоритет, а не взаимоисключающие цели. "
            "Диапазоны — настройка готового плана бота, не строгие границы результата."
        )
    elif step == "experience":
        explanation = (
            "Это выбранный тобой уровень нагрузки: 2, 3 или 4 подхода в стандартных программах. "
            "Если начинаешь, выбирай начальный. Позже его можно сменить в настройках."
        )

    text = screen(title, progress, question, explanation)

    markup = None # если rows пйстой кнопок нет
    if rows:
        markup = keyboard(rows)

    await message.answer(text, reply_markup=markup)


async def pain_screen(content, message, state):# выбор опасных зон
    data = await state.get_data()
    chosen = data.get("pain", []) # если список нет, то список пустйо
    dede = (data["pain_context"] == "onboarding") # тру или фолз

    buttons = []
    for key, name in PAIN_NAMES.items(): # ключ и значение из словаря
        name1 = name
        if key in chosen:
            name1 = "✓ " + name

        action = "pain:toggle:" + key # kakoe znacenie poluchit
        button = (name1, action)
        buttons.append(button)

    rows = []
    for index in range(0, len(buttons), 2): # добавляем снокпи так, чтобы было по две в ряду
        row = buttons[index:index + 2]
        rows.append(row)

    clear_button = ("👌 Ничего не болит", "pain:none")
    done_button = ("✅ Готово", "pain:done")
    rows.append([clear_button])
    rows.append([done_button])

    if dede:
        subtitle = "Анкета · шаг 5 из 8"
    else:
        subtitle = "Выбери зоны, которые нужно учитывать."
        back = home_button()
        rows.append(back)

    chosen_text = "Ограничения не выбраны."
    if chosen:
        chosen_names = []
        for key in chosen:
            chosen_names.append(PAIN_NAMES[key]) # pain_names возвращает название проблемной зоны
        names = ", ".join(chosen_names)
        chosen_text = f"Выбрано: {names}"

    notice = ""
    if requires_individual_plan(chosen):
        notice = INDIVIDUAL_PLAN_NOTICE

    title = "🩹 Ограничения нагрузки"
    question = content.say("pain")
    instruction = (
        "Можно выбрать несколько пунктов. «Ничего не болит» очищает выбор; «Готово» сохраняет его. "
        "Учитывай и ограничения врача, даже если сейчас нет боли."
    )
    safety_text = (
        "Это фильтр нагрузки, не диагностика. Если появилась боль, останови упражнение. "
        "Стойкую или острую боль обсуди с врачом. Снятие отметки не означает разрешение на нагрузку."
    )

    text = screen(title, subtitle, question, instruction, chosen_text, notice, safety_text)
    markup = keyboard(rows)
    await message.answer(text, reply_markup=markup)
