from datetime import date
from html import escape
from urllib.parse import quote, urlencode

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from gymbot.gleb.core import friends
from gymbot.maxim.ui.common import home_button, keyboard, screen


async def show_friends(store, message, uid, page=0):
    people = friends.friend_list(store, uid)
    last = max(0, (len(people) - 1) // 10)
    page = min(page, last)
    rows = [[(p["name"], f"friend:view:{p['id']}")] for p in people[page * 10 : page * 10 + 10]]
    pages = []
    if page > 0:
        pages.append(("← Назад", f"friend:list:{page - 1}"))
    if page < last:
        pages.append(("Дальше →", f"friend:list:{page + 1}"))
    if pages:
        rows.append(pages)
    rows += [[("Пригласить друга", "friend:new")], home_button()]
    hint = "Выбери имя, чтобы открыть дневник." if people else "Пока друзей нет. Отправь первое приглашение."
    await message.answer(screen(f"👥 Друзья · {len(people)}", hint), reply_markup=keyboard(rows))


async def show_invite(store, message, uid, token):
    try:
        owner = friends.inviter(store, uid, token)
    except ValueError as exc:
        await message.answer(screen("💬 Приглашение", escape(str(exc))))
        return
    await message.answer(
        "<b>🤝 Приглашение в друзья</b>\n\n"
        f"<b>{escape(owner['name'])}</b> предлагает добавить друг друга в друзья.\n\n"
        "После принятия вы оба увидите число дней в зале за неделю, даты и упражнения пяти последних "
        "завершённых тренировок. Вес, заметки и самочувствие остаются личными.",
        reply_markup=keyboard([[("Принять", "friend:accept:" + token), ("Пропустить", "friend:list:0")]]),
    )


async def friends_action(store, content, message, uid, action):
    parts = action.split(":")
    kind = parts[1]
    if action == "friend:done":
        await show_friends(store, message, uid)
        return
    if kind != "new" and len(parts) != 3:
        raise ValueError("Кнопка устарела. Вернись в меню.")
    if kind == "new":
        me = await message.bot.get_me()
        token = friends.new_invite(store, uid)
        link = f"https://t.me/{me.username}?start=f_{token}"
        name = store.user(uid)["name"]
        invitation = (
            f"{name} приглашает тебя в друзья в GymBro Bot 🏋️\n"
            "Открой ссылку и прими приглашение, чтобы видеть посещения зала "
            "и последние тренировки друг друга."
        )
        share_url = "https://t.me/share/url?" + urlencode({"url": link, "text": invitation}, quote_via=quote)
        buttons = [
            [InlineKeyboardButton(text="Отправить другу", url=share_url)],
            [InlineKeyboardButton(text="Готово", callback_data="friend:done")],
        ]
        await message.answer(
            screen(
                "✉️ Пригласи друга",
                "Нажми «Отправить другу», выбери чат и отправь приглашение.",
                "<i>Ссылку может принять один человек.</i>\nПосле отправки нажми «Готово».",
            ),
            reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        )
        return
    if kind == "accept":
        owner = friends.accept(store, uid, parts[2])
        await message.answer(
            screen(
                "🤝 Теперь вы друзья",
                f"Открой дневник {escape(owner['name'])}, чтобы увидеть последние тренировки.",
            ),
            reply_markup=keyboard(
                [[("Открыть дневник", f"friend:view:{owner['id']}")], [("← Друзья", "friend:list:0")]]
            ),
        )
        return
    number = int(parts[2])
    if not 0 <= number < 2**63:
        raise ValueError("Кнопка устарела. Вернись в меню.")
    if kind == "list":
        await show_friends(store, message, uid, number)
    elif kind == "remove":
        friends.remove(store, uid, number)
        await show_friends(store, message, uid)
    elif kind == "view":
        days, workouts = friends.progress(store, uid, number)
        name = escape(store.one("SELECT name FROM users WHERE id=?", (number,))["name"])
        lines = [
            f"<b>📒 Дневник · {name}</b>\n",
            f"🏋️ Дней в зале с понедельника: <b>{days}</b>",
            "\n<b>Последние тренировки</b>",
        ]
        places = {"gym": "зал", "home": "дома", None: "место не указано"}
        for w in workouts:
            day = date.fromisoformat(w["local_day"]).strftime("%d.%m.%Y")
            names = [
                escape(content.exercises.get(key, {}).get("name", "Упражнение из архива"))
                for key in w["exercises"]
            ]
            lines.append(
                f"\n<b>{day}</b> · {places.get(w['location'], 'место не указано')}\n"
                + "\n".join("• " + name for name in names)
            )
        if not workouts:
            lines.append("Завершённых тренировок пока нет.")
        if any(w["location"] is None for w in workouts):
            lines.append("Занятия без указанного места не входят в счётчик зала.")
        await message.answer(
            "\n".join(lines),
            reply_markup=keyboard(
                [
                    [("Совместная цель", f"goal:open:{number}")],
                    [("Удалить из друзей", f"friend:remove:{number}")],
                    [("← Друзья", "friend:list:0")],
                ]
            ),
        )
    else:
        raise ValueError("Кнопка устарела. Открой /menu.")
