from __future__ import annotations

from datetime import date
from html import escape

from gymbot.gleb.core import goals
from gymbot.gleb.core.restrictions import INDIVIDUAL_PLAN_NOTICE, requires_individual_plan
from gymbot.gleb.ui.goals import score
from gymbot.robert.content import EXPERIENCE_NAMES, GROUP_NAMES, WORKOUT_UNITS, format_workout_number

from .common import POINTS_PER_WORKOUT, Flow, home_button, keyboard, plan, rank_text, screen


async def training(store, content, message, uid, state):
    await state.clear()
    if requires_individual_plan(store.user(uid)["pain"]):
        rows = [[("🩹 Проверить ограничения", "nav:pain")], home_button()]
        if store.active(uid):
            rows.insert(0, [("✅ Завершить занятие", "finish")])
            if not store.one("SELECT id FROM sets WHERE workout_id=?", (store.active(uid)["id"],)):
                rows.insert(0, [("Отменить пустую тренировку", "cancel_empty")])
        await message.answer(
            screen("🩹 Нужен индивидуальный подбор", INDIVIDUAL_PLAN_NOTICE), reply_markup=keyboard(rows)
        )
        return
    _key, program, exercises, skipped = plan(store, content, uid)
    text = screen(
        "🏋️ " + program["name"],
        content.say("start"),
        "Уровень нагрузки: " + EXPERIENCE_NAMES[store.user(uid)["experience"]],
        "📍 " + content.adaptation["equipment"][store.user(uid)["location"]],
        "<b>Нажми упражнение и пришли вес + повторы одним сообщением.</b>\n\n<b>План на занятие</b>\n"
        + "\n".join(f"• {escape(ex['name'])} · <b>{ex['sets']} × {ex['reps']}</b>" for ex in exercises),
    )
    if skipped:
        text += (
            "\n\n🩹 Нет подходящей замены: "
            + ", ".join(GROUP_NAMES[g] for g in skipped)
            + ". Эти группы пропущены."
        )
    rows = [[("🤸 Разминка", "warm:guide")]]
    rows += [[("📝 " + ex["name"], "fast:" + ex["id"])] for ex in exercises]
    if store.active(uid):
        rows += [[("✅ Завершить", "finish")]]
        if not store.one("SELECT id FROM sets WHERE workout_id=?", (store.active(uid)["id"],)):
            rows += [[("Отменить пустую тренировку", "cancel_empty")]]
    elif exercises:
        rows += [[("▶ Начать тренировку", "begin")]]
    rows += [home_button()]
    await message.answer(text, reply_markup=keyboard(rows))


async def weight_screen(store, content, message, state, uid):
    data = await state.get_data()
    ex = content.exercises[data["exercise"]]
    token = data["token"]
    weight = data["weight"]
    await state.set_state(Flow.weight)
    rows = []
    if ex["uses_weight"]:
        rows += [
            [
                ("-2,5 кг", f"w:{token}:-"),
                (f"{weight:g} кг", f"w:{token}:ok"),
                ("+2,5 кг", f"w:{token}:+"),
            ],
            [("5 кг", f"w:{token}:5"), ("10 кг", f"w:{token}:10"), ("20 кг", f"w:{token}:20")],
            [("30 кг", f"w:{token}:30"), ("40 кг", f"w:{token}:40"), ("60 кг", f"w:{token}:60")],
        ]
    rows += [[("Далее → повторы", f"w:{token}:ok")], [("← Тренировка", "nav:train")]]
    await message.answer(
        screen(
            "⚖️ Рабочий вес",
            f"<b>{escape(ex['name'])}</b>\n{content.say('weight_prompt')}",
            f"{escape(ex['weight_hint'])}\nВыбрано: <b>{weight:g} кг</b>",
            "Можно ввести свой вес сообщением, например 12,5."
            if ex["uses_weight"]
            else "Для этого упражнения учитываем повторы, без 1RM.",
        ),
        reply_markup=keyboard(rows),
    )


async def reps_screen(store, content, message, state, uid):
    data = await state.get_data()
    await state.set_state(Flow.reps)
    token = data["token"]
    rows = [
        [(str(n), f"r:{token}:{n}") for n in [6, 8, 10]],
        [(str(n), f"r:{token}:{n}") for n in [12, 15, 20]],
        [("← Вес", f"backweight:{token}")],
    ]
    await message.answer(
        screen(
            "🔢 Сколько повторений?",
            content.say("reps_prompt"),
            "Выбери кнопку или пришли число от <b>1 до 50</b>.",
            "<i>Оценка 1RM считается только для 1–12 повторов.</i>",
        ),
        reply_markup=keyboard(rows),
    )


async def confirm_set(content, message, state, uid, reps):
    await state.update_data(reps=reps)
    await state.set_state(Flow.confirm)
    data = await state.get_data()
    ex = content.exercises[data["exercise"]]
    await message.answer(
        screen(
            "📝 Проверь подход",
            escape(ex["name"]),
            f"<b>{data['weight']:g} кг × {reps}</b>",
            "Всё верно? Сохрани результат кнопкой ниже.",
        ),
        reply_markup=keyboard(
            [
                [("✅ Сохранить", "save:" + data["token"])],
                [("← Изменить вес", "backweight:" + data["token"])],
            ]
        ),
    )


async def finish(store, content, message, uid, state, note):
    data = await state.get_data()
    active = store.active(uid)
    if not active or active["id"] != data.get("workout_id"):
        raise ValueError("Тренировка уже закрыта. Открой /menu.")
    completed = store.finish_workout(uid, data["wellbeing"], note)
    await state.clear()
    text = (
        content.say("finished")
        + f"\n+{POINTS_PER_WORKOUT} очков\n"
        + rank_text(completed)
    )
    shared = goals.active_for(store, uid)
    if shared:
        text += "\n\n<b>Совместные цели</b>\n" + "\n".join(score(store, goal) for goal in shared[:3])
        if len(shared) > 3:
            text += "\nОстальные цели — в дневниках друзей."
    summary = store.workout_summary(uid, active["id"])
    await summary_screen(store, content, message, uid, summary, intro=(text,))


async def summary_screen(store, content, message, uid, summary, intro=()):
    if summary is None:
        await message.answer(
            "Здесь появится итог первой завершённой тренировки.",
            reply_markup=keyboard([[("🏋️ Тренировка", "nav:train")], home_button()]),
        )
        return
    day = date.fromisoformat(summary["day"]).strftime("%d.%m.%Y")
    sets = sum(exercise["sets"] for exercise in summary["exercises"])
    lines = [
        f"<b>📋 Итог тренировки · {day}</b>\n",
        f"Подходов: <b>{sets}</b> · Самочувствие: <b>{summary['wellbeing']}/5</b>\n",
        *intro,
        "",
    ]
    for row in summary["exercises"]:
        key = row["exercise"]
        exercise = content.exercises.get(key)
        name = escape(exercise["name"] if exercise else key)
        metric = row["metric"]
        unit = WORKOUT_UNITS[metric]
        current = format_workout_number(row[metric])
        if previous := row["previous"]:
            previous_day = date.fromisoformat(previous["day"]).strftime("%d.%m")
            before = format_workout_number(previous[metric])
            change = format_workout_number(row["change"], signed=True)
            comparison = f"прошлый раз ({previous_day}) {before} → сейчас <b>{current} {unit}</b> ({change})"
        else:
            comparison = f"сейчас <b>{current} {unit}</b> · пока без сравнения"
        lines.append(f"<b>{name}</b> · {row['sets']} подх.\n{comparison}")
        if row["best_1rm"] is not None:
            best = format_workout_number(row["best_1rm"])
            lines.append(f"↗️ Лучший 1RM по Эпли за занятие: {best} кг")
        lines.append("")

    await message.answer(
        "\n".join(lines).strip(),
        reply_markup=keyboard(
            [
                [("📈 Прогресс", "nav:progress")],
                [("Как считаются показатели?", "nav:metrics")],
                home_button(),
            ]
        ),
    )
