from datetime import date, timedelta
from html import escape

from aiogram.exceptions import TelegramAPIError

from gymbot.gleb.core import friends, goals
from gymbot.maxim.ui.common import keyboard, screen


def period(goal):
    start = date.fromisoformat(goal["week_start"])
    end = start + timedelta(days=6)
    return f"{start:%d.%m}–{end:%d.%m}"


def score(store, goal):
    target = goal["target"]
    lines = []
    completed = 0
    for member in (goal["first_id"], goal["second_id"]):
        days = friends.gym_days(store, member, goal["week_start"])
        name = escape(store.user(member)["name"])
        lines.append(f"{name} {min(days, target)}/{target}")
        if days >= target:
            completed += 1
    if completed == 2:
        lines.append("✅ Цель выполнена!")
    return " · ".join(lines)


def invitation(store, goal):
    name = escape(store.user(goal["sender"])["name"])
    text = screen(
        "🤝 Совместная цель",
        f"{name} предлагает совместную цель на <b>{period(goal)}</b>.",
        f"🎯 Дней в зале для каждого: <b>{goal['target']}</b>",
        "<i>Учитываются завершённые тренировки с понедельника.</i>",
    )
    rows = [[("Принять цель", f"goal:accept:{goal['id']}"), ("Отклонить", f"goal:decline:{goal['id']}")]]
    return text, rows


async def show_goal(store, message, uid, other, notice=""):
    goal = goals.current(store, uid, other)
    name = escape(store.user(other)["name"])
    if not goal:
        text = screen(
            "🤝 Совместная цель",
            f"Твой напарник: <b>{name}</b>",
            "Сколько разных дней на этой неделе каждый из вас сходит в зал?",
        )
        rows = [[(str(n), f"goal:set:{other}:{n}") for n in (1, 2, 3)]]
    elif goal["accepted"]:
        text = screen("🤝 Совместная цель", f"<b>{period(goal)}</b>", score(store, goal))
        rows = [[("Обновить счёт", f"goal:open:{other}")]]
    elif uid == goal["sender"]:
        text = screen(
            "⏳ Предложение отправлено",
            f"Цель с <b>{name}</b> на {period(goal)}.",
            f"Дней в зале для каждого: <b>{goal['target']}</b>. Ждём ответа.",
        )
        rows = [[("Проверить ответ", f"goal:open:{other}")]]
    else:
        text, rows = invitation(store, goal)
    rows.append([("← Дневник друга", f"friend:view:{other}")])
    await message.answer(f"{notice}\n\n{text}" if notice else text, reply_markup=keyboard(rows))


async def goal_action(store, message, uid, action):
    parts = action.split(":")
    kind = parts[1]
    if len(parts) != (4 if kind == "set" else 3) or not parts[2].isascii() or not parts[2].isdecimal():
        raise ValueError("Кнопка устарела. Открой раздел «Друзья».")
    number = int(parts[2])
    if not 0 < number < 2**63:
        raise ValueError("Кнопка устарела. Открой раздел «Друзья».")
    if kind == "open":
        await show_goal(store, message, uid, number)
    elif kind == "set":
        goal = goals.propose(store, uid, number, int(parts[3]))
        text, rows = invitation(store, goal)
        try:
            await message.bot.send_message(number, text, reply_markup=keyboard(rows))
            notice = "Бот отправил предложение другу."
        except TelegramAPIError:
            notice = "Уведомление доставить не удалось. Друг может принять цель в твоём дневнике."
        await show_goal(store, message, uid, number, notice)
    elif kind in ("accept", "decline"):
        other = goals.respond(store, uid, number, accept=kind == "accept")
        notice = "Вы приняли цель!" if kind == "accept" else "Предложение отклонено."
        await show_goal(store, message, uid, other, notice)
    else:
        raise ValueError("Кнопка устарела. Открой раздел «Друзья».")
