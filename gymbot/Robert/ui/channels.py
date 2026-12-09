"""Подборка публичных каналов: описания из каталога, переходы прямо в Telegram."""

from html import escape

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, LinkPreviewOptions

from gymbot.maxim.ui.common import screen


async def channels_action(content, message, action):
    category = action.removeprefix("channels:")
    if category == "list":
        category = "athletes"
    if category not in content.channels:
        raise ValueError("Открой подборку каналов из раздела «Знания и питание».")
    group = content.channels[category]
    blocks = [
        f"<b>{escape(group['title'])}</b>\n{escape(group['intro'])}",
    ]
    rows = [
        [InlineKeyboardButton(text=channel["name"] + " ↗", url=channel["url"])] for channel in group["items"]
    ]
    rows.append(
        [
            InlineKeyboardButton(
                text=("✓ " if key == category else "") + item["tab"], callback_data="channels:" + key
            )
            for key, item in content.channels.items()
        ]
    )
    rows.append(
        [
            InlineKeyboardButton(text="← К знаниям", callback_data="nav:knowledge"),
            InlineKeyboardButton(text="← Меню", callback_data="nav:menu"),
        ]
    )
    await message.answer(
        screen("📡 СПОРТИВНЫЕ КАНАЛЫ", *blocks),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )
