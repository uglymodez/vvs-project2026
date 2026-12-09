from __future__ import annotations

import asyncio
import contextlib

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.storage.memory import MemoryStorage, SimpleEventIsolation
from aiogram.types import (
    BotCommand,
)

from gymbot.gleb.core import Store
from gymbot.maxim.config import Config
from gymbot.maxim.reminders import reminder_loop
from gymbot.maxim.ui.callbacks import callback
from gymbot.maxim.ui.messages import commands, start, text_input
from gymbot.robert.content import Content


def create_dispatcher(store: Store, content: Content) -> Dispatcher:
    router = Router()
    router.message.filter(F.chat.type == "private")
    router.callback_query.filter(F.message.chat.type == "private")
    dp = Dispatcher(
        store=store, content=content, storage=MemoryStorage(), events_isolation=SimpleEventIsolation()
    )
    dp.include_router(router)

    router.message.register(start, CommandStart())
    router.message.register(commands, Command("menu", "help", "privacy", "delete", "cancel"))
    router.callback_query.register(callback)
    router.message.register(text_input)
    return dp


async def run(config: Config):
    content, store = Content(), Store(config.database)
    # Explicit proxy respects cloud/hosting network configuration; aiohttp does not read it by default.
    import os

    from aiogram.client.session.aiohttp import AiohttpSession

    proxy = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy")
    session = AiohttpSession(proxy=proxy) if proxy else AiohttpSession()
    bot = Bot(config.token, session=session, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = create_dispatcher(store, content)
    reminder_task = None
    try:
        await bot.set_my_commands(
            [
                BotCommand(command=key, description=label)
                for key, label in [
                    ("start", "Начать"),
                    ("menu", "Главное меню"),
                    ("help", "Как пользоваться"),
                    ("cancel", "Выйти из диалога"),
                    ("privacy", "О данных"),
                    ("delete", "Удалить профиль"),
                ]
            ]
        )
        await bot.delete_webhook(drop_pending_updates=False)
        reminder_task = asyncio.create_task(reminder_loop(bot, store, content))
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types(), close_bot_session=False)
    finally:
        if reminder_task:
            reminder_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await reminder_task
        await dp.storage.close()
        await bot.session.close()
        store.close()
