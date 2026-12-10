"""Предпросмотр варианта не меняет A/B или личный план пользователя."""

import secrets

from gymbot.gleb.core import select_program
from gymbot.gleb.core.programs import choose_today
from gymbot.gleb.core.restrictions import INDIVIDUAL_PLAN_NOTICE, requires_individual_plan
from gymbot.maxim.ui.common import Flow, home_button, keyboard
from gymbot.maxim.ui.workout import training
from gymbot.robert.content import EXPERIENCE_NAMES


async def today_action(store, content, message, uid, state, action):
    if store.active(uid):
        raise ValueError("Сначала заверши текущую тренировку или продолжи её через меню.")
    user = store.user(uid)
    if requires_individual_plan(user["pain"]):
        raise ValueError(INDIVIDUAL_PLAN_NOTICE)
    data = await state.get_data()
    if action == "today:menu":
        await state.clear()
        await message.answer(
            "<b>🎰 РАНДОМНАЯ ТРЕНИРОВКА</b>\n\nВыбери сложность этого занятия. Уровень в анкете не изменится.",
            reply_markup=keyboard(
                [[(label, "today:level:" + key)] for key, label in EXPERIENCE_NAMES.items()] + [home_button()]
            ),
        )
        return
    if action.startswith("today:level:"):
        level = action.removeprefix("today:level:")
        if level not in EXPERIENCE_NAMES:
            raise ValueError("Выбери сложность кнопкой.")
        await state.set_data({"today_level": level})
        data = await state.get_data()
        action = "today:pick"
    level = data.get("today_level", user["experience"])
    programs = {
        key: content.adapt(program, user)
        for key, program in content.programs.items()
        if program.get("load_level") == level
    }

    if action.startswith("today:start:"):
        if await state.get_state() != Flow.today.state or action != data.get("start_today"):
            raise ValueError("Этот вариант уже закрыт. Выбери рандомную тренировку заново.")
        key = data["today_program"]
        # Ограничения могли измениться после предпросмотра.
        exercises, skipped = select_program(
            programs[key], content.exercises, user["location"], set(user["pain"])
        )
        if not exercises or skipped:
            raise ValueError("Ограничения изменились. Выбери новый вариант тренировки.")
        store.start_workout(uid, key)
        await training(store, content, message, uid, state)
        return
    if action != "today:pick":
        raise ValueError("Кнопка устарела. Открой меню.")
    last = store.one(
        "SELECT program FROM workouts WHERE user_id=? AND finished_at IS NOT NULL ORDER BY julianday(finished_at) DESC, id DESC LIMIT 1",
        (uid,),
    )
    previous = data.get("today_program") or (last["program"] if last else None)
    key = choose_today(programs, content.exercises, user["location"], set(user["pain"]), previous)
    exercises, _ = select_program(programs[key], content.exercises, user["location"], set(user["pain"]))
    start = "today:start:" + secrets.token_hex(8)
    await state.set_state(Flow.today)
    await state.set_data({"today_program": key, "start_today": start, "today_level": level})
    lines = [
        "<b>🎰 Рандомная тренировка</b>\n",
        f"<b>{programs[key]['name']}</b>",
        f"Уровень нагрузки: {EXPERIENCE_NAMES[level]}",
        "",
    ]
    lines += [f"• {ex['name']} · <b>{ex['sets']} × {ex['reps']}</b>" for ex in exercises]
    lines.append("\n<i>Вариант учитывает место и отмеченные ограничения. Твой обычный план сохранится.</i>")
    await message.answer(
        "\n".join(lines),
        reply_markup=keyboard(
            [[("▶ Начать этот вариант", start)], [("🎰 Другой вариант", "today:pick")], home_button()]
        ),
    )
