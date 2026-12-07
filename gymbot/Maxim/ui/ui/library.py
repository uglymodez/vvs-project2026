from __future__ import annotations

from aiogram.types import FSInputFile

from gymbot.gleb.core import personal_goals
from gymbot.robert.content import VIDEO_DIR

from .common import home_button, keyboard
from .targets import set_label


async def exercise_screen(store, content, message, uid, key):
    if key not in content.exercises:
        await message.answer("Такого упражнения нет в справочнике.")
        return
    ex = content.exercises[key]
    rows = []
    user = store.user(uid)
    if user:
        rows.append([("📊 Мой прогресс", f"history:view:{key}:default")])
        rows.append([("🎯 Личная цель", f"target:view:{key}")])
    if user and user["location"] in ex["locations"] and not set(user["pain"]).intersection(ex["loads"]):
        rows.append([("📝 Записать подход", "log:" + key)])
    rows += [[("▶ Показать технику", "video:" + key)], [("← Справочник", "nav:library")], home_button()]
    text = content.exercise_text(key)
    if user and (goal := personal_goals.current(store, uid, key)):
        status = "✅ Цель выполнена" if goal["achieved_at"] else "🎯 Твоя цель"
        text += f"\n\n{status}: {set_label(goal['weight'], goal['reps'])}"
    await message.answer(text, reply_markup=keyboard(rows))


async def exercise_action(store, content, message, uid, action):
    kind, key = action.split(":", 1)
    if key not in content.exercises:
        raise ValueError("Неизвестное упражнение.")
    if kind == "exercise":
        await exercise_screen(store, content, message, uid, key)
    else:
        await message.answer_video(
            FSInputFile(VIDEO_DIR / f"{key}.mp4"),
            supports_streaming=True,
            caption=content.exercises[key]["name"],
            reply_markup=keyboard([[("← Упражнение", "exercise:" + key)]]),
        )
