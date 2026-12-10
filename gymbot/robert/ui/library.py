from __future__ import annotations

from html import escape

from aiogram.types import FSInputFile

from gymbot.gleb.core import personal_goals
from gymbot.gleb.core.restrictions import exercise_available
from gymbot.maxim.ui.common import home_button, keyboard, screen
from gymbot.robert.content import VIDEO_DIR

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
    if user and exercise_available(ex, user["location"], user["pain"]):
        rows.insert(0, [("📝 Записать подход", "fast:" + key)])
    rows += [[("← Справочник", "nav:library")], home_button()]
    text = screen(
        "🏋️ " + ex["name"],
        "<b>Как выполнять</b>\n" + "\n".join(f"{i}. {escape(step)}" for i, step in enumerate(ex["steps"], 1)),
        "<i>При боли останови упражнение.</i>",
    )
    if user and (goal := personal_goals.current(store, uid, key)):
        status = "✅ Цель выполнена" if goal["achieved_at"] else "🎯 Твоя цель"
        text += f"\n\n{status}: {set_label(goal['weight'], goal['reps'])}"
    await message.answer_video(
        FSInputFile(VIDEO_DIR / f"{key}.mp4"),
        supports_streaming=True,
        caption=text,
        reply_markup=keyboard(rows),
    )


async def exercise_action(store, content, message, uid, action):
    key = action.split(":", 1)[1]
    if key not in content.exercises:
        raise ValueError("Неизвестное упражнение.")
    await exercise_screen(store, content, message, uid, key)
