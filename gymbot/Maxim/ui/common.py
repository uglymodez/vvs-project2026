from __future__ import annotations

import math
from html import escape

from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from gymbot.gleb.core.programs import select_program

WEEKDAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


def screen(title, *blocks):
    """Заголовок экранируется; блоки содержат готовую разметку Telegram HTML."""
    return "\n\n".join([f"<b>{escape(title)}</b>", *(block.strip() for block in blocks if block)])


class Flow(StatesGroup):
    quiz = State()
    pain = State()
    weight = State()
    reps = State()
    confirm = State()
    after_set = State()
    wellbeing = State()
    note = State()
    setting = State()
    edit_plan = State()
    meal_time = State()
    today = State()
    exercise_goal = State()
    technique_question = State()
    technique_feedback = State()
    leaderboard_nick = State()
    company_video = State()
    leaderboard_weight = State()
    leaderboard_confirm = State()


def keyboard(rows):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=text, callback_data=data) for text, data in row] for row in rows
        ]
    )


def home_button():
    return [("← Меню", "nav:menu")]


def numeric(text, low, high):
    try:
        value = float(text.strip().replace(",", "."))
    except (ValueError, AttributeError):
        raise ValueError(f"Введи число от {low} до {high}.") from None
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"Нужно число от {low} до {high}.")
    return value


def say(store, content, uid, key, **values):
    return content.say(store.user(uid)["coach"], key, **values)


def plan(store, content, uid, program_key=None):
    user = store.user(uid)
    active = store.active(uid)
    key = program_key
    if active and not key:
        key = active["program"]
    entries = store.personal_plan(uid)
    if not key and entries:
        key = "personal"
    if key == "personal":
        slots = []
        for entry in entries:
            exercise = content.exercises[entry["exercise"]]
            slots.append(
                {
                    "group": exercise["group"],
                    "alternatives": [exercise["id"]],
                    "sets": entry["sets"],
                    "reps": entry["reps"],
                }
            )
        program = {"name": "Моя тренировка", "slots": slots}
    else:
        if not key:
            key = "A" if store.completed_count(uid) % 2 == 0 else "B"
        program = content.adapt(content.programs[key], user)
    exercises, skipped = select_program(program, content.exercises, user["location"], set(user["pain"]))
    return key, program, exercises, skipped
