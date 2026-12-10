"""Карточки команды. Биографии добавляются в каталог без изменения UI."""

from html import escape

from gymbot.maxim.ui.common import home_button, keyboard, screen


async def authors_action(content, message, action):
    text = content.authors["text"].strip()
    await message.answer(
        screen(
            "👥 АВТОРЫ",
            escape(text) if text else "🚧 Здесь скоро появятся история команды.",
        ),
        reply_markup=keyboard([home_button()]),
    )
