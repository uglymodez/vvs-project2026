"""Одно сообщение на подход; последняя кнопка позволяет повторить его."""

import re
import secrets
from html import escape

from gymbot.gleb.core.restrictions import exercise_available

from .common import Flow, home_button, keyboard, numeric, plan, screen


def parse_set(text, uses_weight):
    parts = re.split(r"\s*[xх×*]\s*|\s+", text.strip().lower())
    if len(parts) == 1 and not uses_weight:
        parts = ["0", parts[0]]
    if len(parts) != 2 or not parts[1].isdigit():
        raise ValueError(
            "Пришли вес и повторы: 60 10 или 60×10. Без внешнего веса — только повторы, например 15."
        )
    weight = numeric(parts[0], 0.1 if uses_weight else 0, 1000)
    reps = int(parts[1])
    if not 1 <= reps <= 50 or (not uses_weight and weight != 0):
        raise ValueError("Повторы — целое число от 1 до 50. Для упражнения без веса укажи только повторы.")
    return weight, reps


async def fast_action(store, content, message, uid, state, action):
    if action.startswith("repeat:"):
        data = await state.get_data()
        if await state.get_state() != Flow.quick_set.state or action != "repeat:" + data.get("token", ""):
            raise ValueError("Эта кнопка уже использована. Повторить можно последней кнопкой под записью.")
        if data.get("last_reps") is None:
            raise ValueError("Сначала введи первый подход.")
        await save_fast(store, content, message, uid, state, data["last_weight"], data["last_reps"])
        return
    key = action.split(":", 1)[1]
    if key not in content.exercises:
        raise ValueError("Упражнение не найдено.")
    ex = content.exercises[key]
    user = store.user(uid)
    if not exercise_available(ex, user["location"], user["pain"]):
        raise ValueError("Упражнение недоступно с учётом места и ограничений.")
    workout = store.active(uid) or store.start_workout(uid, plan(store, content, uid)[0])
    last = store.one(
        "SELECT weight,reps FROM sets WHERE user_id=? AND exercise=? ORDER BY id DESC LIMIT 1", (uid, key)
    )
    token = secrets.token_hex(12)
    await state.set_state(Flow.quick_set)
    await state.set_data(
        {
            "exercise": key,
            "workout_id": workout["id"],
            "token": token,
            "last_weight": last["weight"] if last else None,
            "last_reps": last["reps"] if last else None,
        }
    )
    rows = []
    if last:
        rows.append([(f"🔁 Повторить {last['weight']:g} × {last['reps']}", "repeat:" + token)])
    rows += [
        [("▶ Техника упражнения", "video:" + key)],
        [("← К упражнениям", "nav:train")],
        home_button(),
    ]
    await message.answer(
        screen(
            "⚡ ЗАПИСЬ ПОДХОДА",
            escape(ex["name"]),
            "Пришли <code>60 10</code> — это 60 кг × 10 повторов. Сразу сохраню, без дополнительных подтверждений."
            if ex["uses_weight"]
            else "Пришли число повторов, например <code>15</code>. Сразу сохраню.",
            escape(ex["weight_hint"]),
        ),
        reply_markup=keyboard(rows),
    )


async def fast_input(store, content, message, uid, state, text):
    data = await state.get_data()
    values = parse_set(text, content.exercises[data["exercise"]]["uses_weight"])
    weight = values[0]
    reps = values[1]
    await save_fast(
        store, content, message, uid, state, weight, reps, submission_key=f"msg:{uid}:{message.message_id}"
    )


async def save_fast(store, content, message, uid, state, weight, reps, submission_key=None):
    data = await state.get_data()
    workout = store.active(uid)
    if not workout or workout["id"] != data["workout_id"]:
        raise ValueError("Тренировка уже завершена. Открой новую через /menu.")
    ex = content.exercises[data["exercise"]]
    result = store.add_set(uid, ex, weight, reps, submission_key or data["token"])
    if result["duplicate"]:
        raise ValueError("Подход уже записан. Используй последнюю кнопку.")
    token = secrets.token_hex(12)
    await state.update_data(token=token, last_weight=weight, last_reps=reps)
    count = store.one(
        "SELECT COUNT(*) AS n FROM sets WHERE workout_id=? AND exercise=?", (workout["id"], ex["id"])
    )["n"]
    details = f"<b>{escape(ex['name'])}</b>\n{weight:g} кг × {reps} · подход №{count}"
    if result["epley"] is not None:
        details += f"\nРасчётный 1RM: {result['epley']:.1f} кг"
        details += f" · Бржицки: {result['brzycki']:.1f} кг"
        details += f"\nОтносительная сила: {result['epley'] / store.user(uid)['weight']:.2f} веса тела"
        if result["pr"]:
            details += "\n" + content.say("pr")
    details += f"\nОтдых: {ex['rest_seconds']} секунд."
    if result["reached_goal"]:
        details += "\n🎯 Личная цель выполнена!"
    await message.answer(
        screen(
            "✅ ПОДХОД ЗАПИСАН",
            details,
            "Отправь следующий подход сообщением или нажми «Повторить».",
        ),
        reply_markup=keyboard(
            [
                [(f"🔁 Повторить {weight:g} × {reps}", "repeat:" + token)],
                [("🏋️ Другое упражнение", "nav:train")],
                [("✅ Завершить тренировку", "finish")],
            ]
        ),
    )
