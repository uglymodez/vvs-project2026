from aiogram.types import BufferedInputFile

from gymbot.robert.media.exercise_chart import METRICS, exercise_chart

from .common import home_button, keyboard, screen


async def history_action(store, content, message, uid, action):
    if action == "history:choose":
        rows = [[(ex["name"], f"history:view:{key}:default")] for key, ex in content.exercises.items()]
        await message.answer(
            screen(
                "📈 Прогресс упражнения",
                "Выбери упражнение для графика.\nЗатем можно переключить 1RM, объём или повторы.",
            ),
            reply_markup=keyboard(rows + [home_button()]),
        )
        return
    parts = action.split(":")
    if len(parts) != 4 or parts[1] != "view" or parts[2] not in content.exercises:
        raise ValueError("График недоступен. Выбери упражнение заново.")
    key, metric = parts[2:]
    exercise = content.exercises[key]
    if metric == "default":
        metric = "best_1rm" if exercise["ranked"] else "reps"
    if metric not in METRICS:
        raise ValueError("Неизвестный показатель графика.")
    history = store.exercise_history(uid, key)
    buttons = [("Объём", f"history:view:{key}:volume"), ("Повторы", f"history:view:{key}:reps")]
    if exercise["ranked"]:
        buttons.insert(0, ("1RM", f"history:view:{key}:best_1rm"))
    caption = (
        "<b>📈 Прогресс упражнения</b>\n\nТолько завершённые занятия.\n\n1RM по Эпли — оценка по подходам с весом на 1–12 повторов. "
        "Объём и повторы зависят и от числа подходов: сравнивай похожие занятия."
    )
    await message.answer_photo(
        BufferedInputFile(
            exercise_chart(history, exercise["name"], metric), filename="exercise-progress.png"
        ),
        caption=caption,
        reply_markup=keyboard([buttons, [("← Другое упражнение", "history:choose")], home_button()]),
    )
