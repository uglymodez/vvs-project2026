"""Предпросмотр варианта не меняет A/B или личный план пользователя."""

import secrets

from gymbot.gleb.core import select_program
from gymbot.gleb.core.programs import choose_today

from .common import Flow, home_button, keyboard
from .workout import training


async def today_action(store, content, message, uid, state, action):
    if store.active(uid):
        raise ValueError("Сначала заверши текущую тренировку или продолжи её через меню.")
    user = store.user(uid)
    data = await state.get_data()
    programs = {key: content.adapt(program, user) for key, program in content.programs.items()}
    if action.startswith("today:start:"):
        if await state.get_state() != Flow.today.state or action != data.get("start_today"):
            raise ValueError("Этот вариант уже закрыт. Выбери случайную тренировку заново.")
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
    await state.set_data({"today_program": key, "start_today": start})
    lines = ["<b>🎲 Случайная тренировка</b>\n", f"<b>{programs[key]['name']}</b>", ""]
    lines += [f"• {ex['name']} · <b>{ex['sets']} × {ex['reps']}</b>" for ex in exercises]
    lines.append("\n<i>Вариант учитывает место и отмеченные ограничения. Твой обычный план сохранится.</i>")
    await message.answer(
        "\n".join(lines),
        reply_markup=keyboard(
            [[("▶ Начать этот вариант", start)], [("🎲 Другой вариант", "today:pick")], home_button()]
        ),
    )
