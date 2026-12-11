from __future__ import annotations

import asyncio
import contextlib

from aiogram import Bot, Dispatcher, F, Router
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


def create_dispatcher(store: Store, content: Content) -> Dispatcher: # какая функция что обрабатывает событие
    router = Router() # для регистрации нажатий

    storage = MemoryStorage() # хранимм текущий шаг
    poryadok = SimpleEventIsolation()

    dp = Dispatcher(
        store=store,
        content=content,
        storage=storage,
        events_isolation=poryadok,
    )

    dp.include_router(router) # подключаем роутер к диспетчеру

    router.message.register(start, CommandStart())
    router.message.register(commands, Command("menu", "help", "privacy", "delete", "cancel"))
    router.callback_query.register(callback) # нажатие кнопки с callback_data отправляет в callback()
    router.message.register(text_input)
    return dp


async def run(config: Config):

    content = Content()
    store = Store(config.database)

    bot = Bot(config.token)
    dp = create_dispatcher(store, content)


    commands = [
        BotCommand(command="start", description="Начать"),
        BotCommand(command="menu", description="Главное меню"),
        BotCommand(command="help", description="Как пользоваться"),
        BotCommand(command="cancel", description="Выйти из диалога"),
        BotCommand(command="privacy", description="О данных"),
        BotCommand(command="delete", description="Удалить профиль"),
    ]

    reminder_task = None
    try:
        await bot.set_my_commands(commands)

        reminder_task = asyncio.create_task(reminder_loop(bot, store, content)) # проверяем нужно ли отправлять напоминание
        update_types = dp.resolve_used_update_types()

        await dp.start_polling(
            bot,
            allowed_updates=update_types,
            close_bot_session=False,
        )
    finally:
        if reminder_task:
            reminder_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await reminder_task

        await bot.session.close()
        store.close()