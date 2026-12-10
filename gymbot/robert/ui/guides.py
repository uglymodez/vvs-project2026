"""Опубликованные гайды Telegraph и запасной просмотр внутри бота."""

from html import escape

from aiogram.types import BufferedInputFile, InlineKeyboardButton, InlineKeyboardMarkup

from gymbot.maxim.ui.common import keyboard, screen

from .warmup import VIDEO_URL


def article_html(article):
    parts = []
    parts.append('<p class="lead">' + escape(article["intro"]) + "</p>")
    for title, text in article["sections"]:
        parts.append("<h2>" + escape(title) + "</h2><p>" + escape(text) + "</p>")
    sources = "".join(
        f'<li><a href="{escape(url, quote=True)}">{escape(name)}</a></li>' for name, url in article["sources"]
    )
    return (
        '<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>"
        + escape(article["title"])
        + "</title><style>body{margin:0;background:#faf8f3;color:#24211f;font:19px/1.7 Georgia,serif}"
        "main{max-width:740px;padding:32px 22px 80px;margin:auto}h1{font:700 34px/1.2 system-ui}h2{font:700 25px/1.3 system-ui;margin-top:38px}"
        ".byline{font:14px system-ui;color:#756f66}.lead{font-size:22px}a{color:#ac4c20}</style>"
        "<main><h1>"
        + escape(article["title"])
        + '</h1><p class="byline">'
        + escape(article["author"])
        + "</p>"
        + "".join(parts)
        + "<h2>Источники</h2><ul>"
        + sources
        + "</ul></main></html>"
    )


async def guides_screen(content, message):
    rows = [
        [
            InlineKeyboardButton(text=a["title"], url=a["url"])
            if a.get("url")
            else InlineKeyboardButton(text=a["title"], callback_data="guide:view:" + key)
        ]
        for key, a in content.guides.items()
    ]
    rows += [
        [InlineKeyboardButton(text="🎬 РАЗМИНКА · ВИДЕО", url=VIDEO_URL)],
        [InlineKeyboardButton(text="← К знаниям", callback_data="nav:knowledge")],
        [InlineKeyboardButton(text="← Меню", callback_data="nav:menu")],
    ]
    await message.answer(
        screen("📚 ГАЙДЫ", "Выбери книжку — статья сразу откроется в Telegraph."),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )


async def guide_action(content, message, action):
    if action == "guide:list":
        await guides_screen(content, message)
        return
    parts = action.split(":")
    if len(parts) != 3 or parts[1] not in {"view", "file"} or parts[2] not in content.guides:
        raise ValueError("Открой гайд из списка.")
    key = parts[2]
    article = content.guides[key]
    rows = keyboard(
        [
            [("📄 СОХРАНИТЬ СТАТЬЮ", "guide:file:" + key)],
            [("← ГАЙДЫ", "guide:list")],
            [("← Меню", "nav:menu")],
        ]
    )
    if parts[1] == "file":
        await message.answer_document(
            BufferedInputFile(article_html(article).encode("utf-8"), filename=key + ".html"),
            caption=article["title"],
            reply_markup=rows,
        )
        return
    chunks = []
    current = screen(article["title"], escape(article["intro"]))
    for title, text in article["sections"]:
        block = "\n\n<b>" + escape(title) + "</b>\n" + escape(text)
        if len(current) + len(block) > 3600:
            chunks.append(current)
            current = ""
        current += block
    if current:
        chunks.append(current)
    for index, chunk in enumerate(chunks):
        await message.answer(chunk, reply_markup=rows if index == len(chunks) - 1 else None)
