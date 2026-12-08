from html import escape
from urllib.parse import quote, urlencode

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from gymbot.gleb.core import companies
from gymbot.robert.content import format_workout_number

from .common import Flow, home_button, keyboard, screen
from .targets import set_label

PAGE = 8


def page_buttons(prefix, page, more):
    buttons = []
    if page:
        buttons.append(("← Назад", f"{prefix}:{page - 1}"))
    if more:
        buttons.append(("Дальше →", f"{prefix}:{page + 1}"))
    return [buttons] if buttons else []


async def share_invite(store, message, uid):
    me = await message.bot.get_me()
    token = companies.invite(store, uid)
    link = f"https://t.me/{me.username}?start=c_{token}"
    invitation = f"{store.user(uid)['name']} приглашает тебя тренироваться вместе в GymBro 🏋️"
    share = "https://t.me/share/url?" + urlencode({"url": link, "text": invitation}, quote_via=quote)
    buttons = [
        [InlineKeyboardButton(text="Отправить другу", url=share)],
        [InlineKeyboardButton(text="Закрыть ссылку", callback_data="co:close:" + token)],
        [InlineKeyboardButton(text="Готово", callback_data="friend:done")],
    ]
    await message.answer(
        screen(
            "✉️ Пригласить друзей",
            "Отправь одну ссылку другу или в общий чат. Каждый сам нажимает «Вступить» и становится твоим другом.",
            "Участники увидят имена, рейтинг и опубликованные в компании видео. "
            "Твой дневник увидят подтверждённые друзья. Ссылку можно закрыть в любой момент.",
        ),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


async def company_screen(store, message, uid, owner, page=0, token=None):
    if token is None:
        companies.require_member(store, uid, owner)
    people = companies.members(store, owner)
    page = min(page, (len(people) - 1) // PAGE)
    start = page * PAGE
    names = "\n".join("• " + escape(p["name"]) for p in people[start : start + PAGE])
    if token:
        rows = page_buttons(f"co:preview:{token}", page, start + PAGE < len(people))
        rows += [[("Вступить", "co:join:" + token)], [("Пропустить", "friend:list:0")]]
        description = (
            "После вступления вы с создателем станете друзьями и сможете смотреть дневники друг друга. "
            "Участники увидят твоё имя, результаты по упражнениям и видео, которыми ты поделишься здесь. "
            "Позже по этой ссылке смогут вступить и другие."
        )
    else:
        rows = page_buttons(f"co:home:{owner}", page, start + PAGE < len(people))
        rows.append([("🏆 Рейтинг и видео", f"co:ex:{owner}")])
        if uid == owner:
            rows.append([("Пригласить друзей", "friend:new")])
        else:
            rows.append([("Выйти из компании", f"co:leave:{owner}")])
        rows.append([("← Мои компании", "co:list:0")])
        description = (
            "Выбери упражнение в рейтинге, чтобы посмотреть результаты или поделиться видео подхода."
        )
    name = store.user(owner)["name"]
    await message.answer(
        screen(f"👥 Компания · {name}", f"<b>Участники · {len(people)}</b>\n{names}", description),
        reply_markup=keyboard(rows),
    )


async def preview(store, message, uid, token, page=0):
    try:
        owner = companies.invitation(store, uid, token)["owner"]
    except ValueError as exc:
        await message.answer(screen("Приглашение", escape(str(exc))), reply_markup=keyboard([home_button()]))
        return
    await company_screen(
        store, message, uid, owner, page, None if companies.is_member(store, uid, owner) else token
    )


async def my_companies(store, message, uid, page):
    teams = companies.for_user(store, uid)
    page = min(page, max(0, (len(teams) - 1) // PAGE))
    start = page * PAGE
    rows = [[(t["name"], f"co:home:{t['owner']}:0")] for t in teams[start : start + PAGE]]
    rows += page_buttons("co:list", page, start + PAGE < len(teams))
    rows += [[("Пригласить друзей", "friend:new")], [("← Друзья", "friend:list:0")]]
    text = "Выбери компанию по имени создателя." if teams else "Пригласи друзей или прими приглашение."
    await message.answer(screen("👥 Мои компании", text), reply_markup=keyboard(rows))


async def board(store, message, uid, owner, ex):
    top = companies.top_five(store, uid, owner, ex["id"], ex["uses_weight"])
    unit = "кг" if ex["uses_weight"] else "повт."
    lines = [
        f"{i}. {escape(r['name'])} — {format_workout_number(r['score'])} {unit}" for i, r in enumerate(top, 1)
    ]
    metric = (
        "Лучший максимум на 1 повтор: оценка по завершённым подходам или максимум, указанный вручную."
        if ex["uses_weight"]
        else "Больше всего повторений за один подход в завершённой тренировке."
    )
    key = f"{owner}:{ex['id']}"
    await message.answer(
        screen(f"🏆 {ex['name']} · топ-5 компании", metric, "\n".join(lines) or "Результатов пока нет."),
        reply_markup=keyboard(
            [
                [("🎥 Видео участников", f"co:clips:{key}:0")],
                [("Поделиться подходом", f"co:sets:{key}:0")],
                [("← Упражнения", f"co:ex:{owner}")],
            ]
        ),
    )


async def set_or_video_list(store, message, uid, owner, ex, mode, page):
    key = f"{owner}:{ex['id']}"
    offset = page * PAGE
    if mode == "sets":
        records = companies.completed_sets(store, uid, ex["id"], PAGE + 1, offset)
        title = "Выбери свой подход"
        hint = "Сначала запиши подход и заверши тренировку."
        rows = [
            [(f"{r['local_day']} · {set_label(r['weight'], r['reps'])}", f"co:upload:{owner}:{r['id']}")]
            for r in records[:PAGE]
        ]
    else:
        records = companies.videos(store, uid, owner, ex["id"], PAGE + 1, offset)
        title = "Видео участников"
        hint = "В компании пока нет видео этого упражнения."
        rows = [
            [(f"{r['name']} · {set_label(r['weight'], r['reps'])}", f"co:watch:{r['id']}")]
            for r in records[:PAGE]
        ]
    rows += page_buttons(f"co:{mode}:{key}", page, len(records) > PAGE)
    rows.append([("← Рейтинг", f"co:board:{key}")])
    await message.answer(
        screen(title, escape(ex["name"]), "" if records else hint), reply_markup=keyboard(rows)
    )


def number(value):
    if not value.isascii() or not value.isdigit() or int(value) > 2**53:
        raise ValueError("Открой компанию заново.")
    return int(value)


async def company_action(store, content, message, uid, state, action):
    await state.clear()
    _, kind, *args = action.split(":")
    if kind == "list" and len(args) == 1:
        await my_companies(store, message, uid, number(args[0]))
    elif kind == "preview" and len(args) == 2:
        await preview(store, message, uid, args[0], number(args[1]))
    elif kind == "close" and len(args) == 1:
        companies.close_invite(store, uid, args[0])
        await message.answer(
            "Ссылка закрыта. Участники остаются в компании.",
            reply_markup=keyboard([[("Моя компания", f"co:home:{uid}:0")]]),
        )
    elif kind == "join" and len(args) == 1:
        owner = companies.join(store, uid, args[0])
        await company_screen(store, message, uid, owner)
    elif kind == "watch" and len(args) == 1:
        row = companies.video(store, uid, number(args[0]))
        ex = content.exercises[row["exercise"]]
        await message.answer_video(
            row["file_id"],
            caption=screen(ex["name"], f"{escape(row['name'])} · {set_label(row['weight'], row['reps'])}"),
            protect_content=True,
            reply_markup=keyboard([[("← Видео участников", f"co:clips:{row['owner']}:{ex['id']}:0")]]),
        )
    elif args:
        owner = number(args[0])
        companies.require_member(store, uid, owner)
        if kind == "home" and len(args) == 2:
            await company_screen(store, message, uid, owner, number(args[1]))
        elif kind == "leave" and len(args) == 1:
            companies.leave(store, uid, owner)
            await my_companies(store, message, uid, 0)
        elif kind == "ex" and len(args) == 1:
            rows = [[(ex["name"], f"co:board:{owner}:{key}")] for key, ex in content.exercises.items()]
            rows.append([("← Компания", f"co:home:{owner}:0")])
            await message.answer(
                screen("🏆 Рейтинг компании", "Выбери упражнение."), reply_markup=keyboard(rows)
            )
        elif kind == "board" and len(args) == 2:
            await board(store, message, uid, owner, content.exercises[args[1]])
        elif kind in {"clips", "sets"} and len(args) == 3:
            await set_or_video_list(
                store, message, uid, owner, content.exercises[args[1]], kind, number(args[2])
            )
        elif kind == "upload" and len(args) == 2:
            set_id = number(args[1])
            row = companies.own_set(store, uid, set_id)
            ex = content.exercises[row["exercise"]]
            await state.set_state(Flow.company_video)
            await state.set_data({"owner": owner, "set_id": set_id})
            await message.answer(
                screen(
                    "🎥 Поделиться видео",
                    f"{escape(ex['name'])} · {set_label(row['weight'], row['reps'])}",
                    f"Пришли видео в этот чат. Его увидят участники компании «{escape(store.user(owner)['name'])}». "
                    "Новое видео заменит предыдущее для этого подхода в этой компании.",
                ),
                reply_markup=keyboard([[("Отмена", f"co:board:{owner}:{ex['id']}")]]),
            )
        else:
            raise ValueError("Открой компанию заново.")
    else:
        raise ValueError("Открой компанию заново.")


async def receive_video(store, message, uid, state, data):
    if not message.video:
        raise ValueError("Пришли видео как видео в Telegram или нажми /cancel.")
    owner = data["owner"]
    companies.publish(store, uid, owner, data["set_id"], message.video.file_id)
    await state.clear()
    await message.answer(
        "Видео опубликовано в компании.", reply_markup=keyboard([[("Компания", f"co:home:{owner}:0")]])
    )
