"""A short warm-up guide shared by regular and celebrity workouts."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from gymbot.maxim.ui.common import Flow, home_button, screen

VIDEO_URL = "https://www.youtube.com/watch?v=_DAM-7Ctxcs"


async def warmup_action(message, state, action):
    if action != "warm:guide" and not action.startswith("warm:guide:star:"):
        raise ValueError("Открой разминку из раздела тренировок.")
    rows = [
        [InlineKeyboardButton(text="▶ Видео разминки", url=VIDEO_URL)],
    ]
    if action.startswith("warm:guide:star:"):
        key = action.removeprefix("warm:guide:star:")
        data = await state.get_data()
        if (
            await state.get_state() != Flow.today.state
            or data.get("star_key") != key
            or not data.get("star_start")
        ):
            raise ValueError("Предпросмотр устарел. Открой тренировку заново.")
        rows.append([InlineKeyboardButton(text="▶ Начать тренировку", callback_data=data["star_start"])])
        rows.append([InlineKeyboardButton(text="← К плану", callback_data="star:show:" + key)])
    else:
        rows.append([InlineKeyboardButton(text="← К тренировке", callback_data="nav:train")])
    rows.append([InlineKeyboardButton(text=home_button()[0][0], callback_data=home_button()[0][1])])
    await message.answer(
        screen(
            "🤸 Разминка · 5–8 минут",
            "Начни спокойно и постепенно увеличивай амплитуду. Не работай через боль.",
            "<b>1.</b> 1–2 минуты спокойной ходьбы на месте.\n"
            "<b>2.</b> Плавные движения плечами и руками — около минуты.\n"
            "<b>3.</b> Повороты корпуса и движения тазом — около минуты.\n"
            "<b>4.</b> Лёгкие приседания до удобной глубины или шаги на месте — 1–2 минуты.\n"
            "<b>5.</b> Перед первым силовым упражнением сделай лёгкий пробный подход.",
            "Видео — разминка Caroline Girvan на её официальном канале. "
            "При отмеченных ограничениях пропускай движения, вызывающие дискомфорт.",
        ),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )
