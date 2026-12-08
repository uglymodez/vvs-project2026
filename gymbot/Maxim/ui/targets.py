"""Личные цели по упражнениям; совместная цель недели остаётся отдельной."""

from html import escape

from gymbot.gleb.core import personal_goals
from gymbot.robert.content import format_workout_number

from .common import Flow, home_button, keyboard, numeric, screen


def set_label(weight, reps):
    if weight == 0:
        return f"{reps} повт."
    return f"{format_workout_number(weight)} кг × {reps}"


async def show_target(store, content, message, uid, key):
    ex = content.exercises[key]
    goal = personal_goals.current(store, uid, key)
    lines = [f"<b>🎯 Личная цель</b>\n\n{escape(ex['name'])}"]
    rows = [[("Задать новую цель" if goal else "Задать цель", "target:set:" + key)]]
    if goal:
        status = "✅ Выполнена" if goal["achieved_at"] else "🎯 В работе"
        lines.append(f"{status}: <b>{set_label(goal['weight'], goal['reps'])}</b>")
        rows.append([("Убрать цель", f"target:remove:{goal['id']}")])
    last = store.one(
        "SELECT weight,reps FROM sets WHERE user_id=? AND exercise=? ORDER BY id DESC LIMIT 1", (uid, key)
    )
    if last:
        lines.append("Последний подход: <b>" + set_label(last["weight"], last["reps"]) + "</b>")
    lines.append("Цель выполнится, когда новый подход достигнет и нужного веса, и числа повторов.")
    rows += [[("← Все цели", "target:list")], [("← Упражнение", "exercise:" + key)], home_button()]
    await message.answer("\n\n".join(lines), reply_markup=keyboard(rows))


async def target_action(store, content, message, uid, state, action):
    parts = action.split(":")
    if action == "target:list":
        await state.clear()
        goals = {goal["exercise"]: goal for goal in personal_goals.goal_list(store, uid)}
        rows = []
        for key, ex in content.exercises.items():
            goal = goals.get(key)
            mark = "✅ " if goal and goal["achieved_at"] else ("🎯 " if goal else "")
            rows.append([(mark + ex["name"], "target:view:" + key)])
        await message.answer(
            screen("🎯 Мои цели", "Выбери упражнение.\n🎯 — в работе · ✅ — выполнена"),
            reply_markup=keyboard(rows + [home_button()]),
        )
        return
    if len(parts) != 3:
        raise ValueError("Кнопка устарела. Открой список целей.")
    kind, key = parts[1:]
    if kind == "remove":
        personal_goals.remove(store, uid, int(key))
        await target_action(store, content, message, uid, state, "target:list")
        return
    if key not in content.exercises:
        raise ValueError("Такого упражнения нет.")
    await state.clear()
    if kind == "view":
        await show_target(store, content, message, uid, key)
    elif kind == "set":
        await state.set_state(Flow.exercise_goal)
        await state.set_data({"goal_exercise": key})
        instruction = (
            "Пришли <b>вес в кг и повторы</b> через пробел.\nНапример: <code>70 8</code> или <code>12,5 10</code>."
            if content.exercises[key]["uses_weight"]
            else "Пришли число повторов, например 15. Внешний вес для этого упражнения не учитывается."
        )
        await message.answer(
            screen(
                "✏️ Новая цель",
                escape(content.exercises[key]["name"]),
                instruction,
                "<i>Это твой ориентир; бот не назначает рабочий вес.</i>\n/cancel — выйти.",
            ),
            reply_markup=keyboard([[("← Назад", "target:view:" + key)]]),
        )
    else:
        raise ValueError("Кнопка устарела. Открой список целей.")


async def save_target(store, content, message, uid, state, data):
    key = data["goal_exercise"]
    ex = content.exercises[key]
    parts = (message.text or "").split()
    if len(parts) != (2 if ex["uses_weight"] else 1):
        raise ValueError("Нужны вес и повторы, например 70 8." if ex["uses_weight"] else "Нужно число повторов.")
    value = parts[-1]
    if not value.isascii() or not value.isdecimal() or len(value) > 2:
        raise ValueError("Число повторов — целое от 1 до 50.")
    weight = numeric(parts[0], 0.01, 1000) if ex["uses_weight"] else 0
    personal_goals.save(store, uid, ex, weight, int(value))
    await state.clear()
    await show_target(store, content, message, uid, key)
