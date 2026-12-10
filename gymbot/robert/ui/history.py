from gymbot.maxim.ui.common import home_button, keyboard, screen

METRICS = {
    "best_1rm": ("Расчётный 1RM", "кг"),
    "volume": ("Объём", "кг·повт."),
    "reps": ("Повторы", "повт."),
}


async def history_action(store, content, message, uid, action):
    if action == "history:choose":
        rows = [[(ex["name"], f"history:view:{key}:default")] for key, ex in content.exercises.items()]
        await message.answer(
            screen(
                "📈 Прогресс упражнения",
                "Выбери упражнение.\nЗатем можно переключить 1RM, объём или повторы.",
            ),
            reply_markup=keyboard(rows + [home_button()]),
        )
        return
    parts = action.split(":")
    if len(parts) != 4 or parts[1] != "view" or parts[2] not in content.exercises:
        raise ValueError("История недоступна. Выбери упражнение заново.")
    key, metric = parts[2:]
    exercise = content.exercises[key]
    if metric == "default":
        metric = "best_1rm" if exercise["uses_weight"] else "reps"
    if metric not in METRICS:
        raise ValueError("Неизвестный показатель.")
    history = store.exercise_history(uid, key)
    buttons = [("Объём", f"history:view:{key}:volume"), ("Повторы", f"history:view:{key}:reps")]
    if exercise["uses_weight"]:
        buttons.insert(0, ("1RM", f"history:view:{key}:best_1rm"))
    label, unit = METRICS[metric]
    lines = [
        f"{row['day']} · {int(row[metric])} {unit}"
        for row in history[-12:]
        if row[metric] is not None
    ]
    await message.answer(
        screen(exercise["name"], label, "\n".join(lines) or "Пока нет данных для этого показателя."),
        reply_markup=keyboard([buttons, [("← Другое упражнение", "history:choose")], home_button()]),
    )
