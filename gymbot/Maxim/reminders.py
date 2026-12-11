import asyncio
import logging
from datetime import datetime, timezone

from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError, TelegramRetryAfter
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from gymbot.gleb.core.restrictions import INDIVIDUAL_PLAN_NOTICE, requires_individual_plan

from .ui.common import screen

logger = logging.getLogger(__name__)


async def send_due(bot, store, content, now=None): # отправляе  напоиминание
    if now is None:
        now = datetime.now(timezone.utc)

    due_reminders = store.due_reminders(now)

    for uid, day, kind in due_reminders:
        user = store.user(uid)
        if not user:
            continue
        if requires_individual_plan(user["pain"]):
            text = screen("🩹 Ограничения нагрузки", INDIVIDUAL_PLAN_NOTICE)
            label = "Проверить ограничения"
            action = "nav:pain"
        else:
            text = screen(
                "🏋️ Время для тренировки" if kind == "reminder" else "👋 Вернёмся к тренировкам?",
                content.say(kind),
            )
            label = "К тренировке"
            action = "nav:train"
        button = InlineKeyboardButton(text=label, callback_data=action)
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[button]])
        try:
            await bot.send_message(uid, text, reply_markup=keyboard)
        except TelegramForbiddenError:
            store.update_user(uid, reminders=0)
        except TelegramRetryAfter as exc:
            await asyncio.sleep(min(exc.retry_after, 60))
        except TelegramAPIError:
            logger.warning("Reminder delivery failed for user %s", uid)
        else:
            store.mark_delivery(uid, day, kind)


async def reminder_loop(bot, store, content):# постоянно проверяем надо ли вызывать send_due
    while True:
        try:
            await send_due(bot, store, content)
        except Exception:
            logger.exception("Reminder loop failed; retrying next minute")
        await asyncio.sleep(60)
