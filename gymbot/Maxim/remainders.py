import asyncio
import logging
from datetime import datetime, timezone

from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError, TelegramRetryAfter
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

logger = logging.getLogger(__name__)


async def send_due(bot, store, content, now=None):
    for uid, day, kind in store.due_reminders(now or datetime.now(timezone.utc)):
        user = store.user(uid)
        if not user:
            continue
        if kind == "meal":
            meal = store.meal_plan(uid)
            if not meal:
                continue
            text = "Твой рацион на сегодня\n" + content.meal_text(meal["diet"])
            label, action = "Посмотреть рацион", "plans:menu"
        elif kind == "pain_review":
            text = content.say(user["coach"], kind)
            label, action = "Проверить ограничения", "nav:pain"
        else:
            text = content.say(user["coach"], kind)
            for item in store.personal_plan(uid):
                exercise = content.exercises[item["exercise"]]
                if set(user["pain"]).intersection(exercise["loads"]):
                    continue
                text += f"\n{exercise['name']} · {item['sets']} × {item['reps']}"
            label, action = "К тренировке", "nav:train"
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


async def reminder_loop(bot, store, content):
    while True:
        try:
            await send_due(bot, store, content)
        except Exception:
            logger.exception("Reminder loop failed; retrying next minute")
        await asyncio.sleep(60)
