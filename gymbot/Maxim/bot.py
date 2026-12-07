from __future__ import annotations

import asyncio
import contextlib
import os
from dataclasses import dataclass

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.storage.memory import MemoryStorage, SimpleEventIsolation
from aiogram.types import BotCommand
from dotenv import load_dotenv

from gymbot.gleb.core import Store
from gymbot.maxim.reminders import reminder_loop
from gymbot.maxim.ui.callbacks import callback
from gymbot.maxim.ui.messages import commands, start, text_input
from gymbot.robert.content import Content


@dataclass(frozen=True)
class Config:
    token: str
    database: str = "data/gymbot.sqlite3"
    prize_admin_id: int | None = None

    @classmethod
    def load(cls):
        load_dotenv()
        token = os.getenv("BOT_TOKEN", "").strip()
        if not token or token == "put_your_botfather_token_here":
            raise SystemExit(1)
        admin = os.getenv("PRIZE_ADMIN_ID", "").strip()
        if admin and (not admin.isascii() or not admin.isdigit() or int(admin) <= 0):
            raise ValueError("PRIZE_ADMIN_ID должен содержать числовой Telegram ID организатора.")
        return cls(token, os.getenv("DATABASE_PATH", "data/gymbot.sqlite3"), int(admin) if admin else None)


def create_dispatcher(store: Store, content: Content, prize_admin_id=None) -> Dispatcher:
    router = Router()
    router.message.filter(F.chat.type == "private")
    router.callback_query.filter(F.message.chat.type == "private")
    dp = Dispatcher(
        store=store,
        content=content,
        prize_admin_id=prize_admin_id,
        storage=MemoryStorage(),
        events_isolation=SimpleEventIsolation(),
    )
    dp.include_router(router)

    router.message.register(start, CommandStart())
    router.message.register(commands, Command("menu", "help", "privacy", "export", "delete", "cancel"))
    router.callback_query.register(callback)
    router.message.register(text_input)
    return dp


async def run(config: Config):
    content, store = Content(), Store(config.database)
    proxy = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy")
    session = AiohttpSession(proxy=proxy) if proxy else AiohttpSession()
    bot = Bot(config.token, session=session, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = create_dispatcher(store, content, config.prize_admin_id)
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
                    ("export", "Мои данные"),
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
