"""Выбранная пользователем нагрузка; игровые ранги от неё не зависят."""

from gymbot.maxim.ui.common import home_button, keyboard, screen
from gymbot.robert.content import EXPERIENCE_NAMES


async def level_action(store, content, message, uid, state, action):
    level = action.removeprefix("level:")
    if level != "menu":
        if level not in EXPERIENCE_NAMES:
            raise ValueError("Выбери уровень кнопкой из меню.")
        store.update_user(uid, experience=level)
    await state.clear()
    current = store.user(uid)["experience"]
    rows = [
        [(("✓ " if key == current else "") + label, "level:" + key)]
        for key, label in EXPERIENCE_NAMES.items()
    ]
    counts = content.adaptation["experience_sets"]
    await message.answer(
        screen(
            "💪 Уровень нагрузки",
            f"Сейчас: <b>{EXPERIENCE_NAMES[current]}</b>",
            "\n".join(
                f"{label} — {counts[key]} подхода на упражнение." for key, label in EXPERIENCE_NAMES.items()
            ),
            "Уровень задаёшь ты. Он меняет число подходов в стандартных, рандомных и звёздных "
            "тренировках. Повторы зависят от цели анкеты.",
            "<i>Уровень не является оценкой силы или спортивным разрядом. "
            "Ранг зависит от числа завершённых тренировок. "
            "Во время начатой тренировки уровень менять нельзя.</i>",
        ),
        reply_markup=keyboard(rows + [[("🏋️ К тренировкам", "nav:workouts")], home_button()]),
    )
