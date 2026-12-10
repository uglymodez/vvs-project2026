from pathlib import Path
from html import escape

from aiogram.types import FSInputFile

from gymbot.maxim.ui.common import home_button, keyboard, screen


#показываем раздел авторов
async def authors_action(content, message, action):
    #берем текст из authors.json
    text = content.authors["text"]
    footer = content.authors["footer"]

    #путь к фотке авторов
    photo = Path(__file__).resolve().parents[1] / "assets" / "authors.jpg"

    #собираем текст сообщения
    caption = screen(
        "👥 АВТОРЫ GYMBRO BOT",
        escape(text),
        f"<b>{escape(footer)}</b>"
    )

    #кнопка возврата в меню
    buttons = keyboard([home_button()])

    #если фотка есть отправляем ее вместе с текстом
    if photo.is_file():
        await message.answer_photo(
            FSInputFile(photo),
            caption=caption,
            reply_markup=buttons
        )
    else:
        await message.answer(caption, reply_markup=buttons)
