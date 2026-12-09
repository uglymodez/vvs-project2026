from __future__ import annotations

import re
from html import escape
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from aiogram.filters import CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    Message,
)

from gymbot.gleb.ui.friends import show_invite
from gymbot.gleb.ui.leaderboard import board_input
from gymbot.robert.ui.library import exercise_screen
from gymbot.robert.ui.onboarding import onboarding_question
from gymbot.robert.ui.targets import save_target

from .common import Flow, numeric, screen
from .fast_log import fast_input
from .navigation import delete_screen, help_screen, menu, settings
from .workout import confirm_set, finish, reps_screen


async def start(message: Message, state: FSMContext, command: CommandObject, store, content):
    uid = message.from_user.id
    await state.clear()
    payload = command.args or ""
    if payload.startswith("f_"):
        token = payload[2:]
        if store.user(uid):
            await show_invite(store, message, uid, token)
            return
        if re.fullmatch(r"[A-Za-z0-9_-]{24}", token):
            await state.update_data(friend_token=token)
            await message.answer(
                screen("👥 Приглашение в друзья", "Заполни анкету. После неё сможешь принять приглашение.")
            )
    key = payload[3:] if payload.startswith("ex_") else None
    if key in content.exercises:
        await exercise_screen(store, content, message, uid, key)
        if not store.user(uid):
            await message.answer("Чтобы получить программу и сохранять подходы, нажми /start без ссылки.")
        return
    if store.user(uid):
        await menu(store, content, message, uid, state)
    else:
        await message.answer("👋 GymBro Bot. Заполни анкету, чтобы получить тренировку.")
        await onboarding_question(content, message, state, "sex")


async def commands(message: Message, state: FSMContext, command: CommandObject, store, content):
    uid = message.from_user.id
    if command.command == "privacy":
        await message.answer(
            "<b>🔐 Твои данные</b>\n\n<b>Что хранится</b>\nTelegram ID, имя, анкета, ограничения, подходы, самочувствие и заметки. "
            "Данные находятся у владельца сервера бота в SQLite. Не пиши диагнозы и лишние личные сведения. "
            "/delete — удаление профиля и связанных записей после подтверждения. "
            "\n\n<b>Что видят другие</b>\nПодтверждённым друзьям видны дни в зале за неделю и пять последних тренировок с упражнениями. "
            "Если вступить в лидерборд, его участникам и зрителям будут видны ник и лучшие результаты. "
            "\n\n<b>Удаление</b>\nУдаление друга закрывает дальнейший просмотр для обоих. Копии сообщений в Telegram и резервные копии сервера удаляются отдельно владельцем. "
            "Ранги — игровые оценки, бот не заменяет тренера или врача."
        )
        return
    if not store.user(uid):
        await message.answer("Сначала нажми /start и заполни анкету.")
        return
    if command.command in {"menu", "cancel"}:
        await menu(store, content, message, uid, state)
    elif command.command == "help":
        await help_screen(store, content, message, uid)
    else:
        await delete_screen(message, state)


async def text_input(message: Message, state: FSMContext, store, content):
    uid = message.from_user.id
    text = message.text or ""
    current, data = await state.get_state(), await state.get_data()
    try:
        if current == Flow.onboarding.state:
            step = data["step"]
            if step == "weight":
                await state.update_data(weight=numeric(text, 25, 350))
                await onboarding_question(content, message, state, "height")
            elif step == "height":
                await state.update_data(height=numeric(text, 100, 250))
                profile = await state.get_data()
                store.register(uid, message.from_user.first_name, profile)
                await state.clear()
                await message.answer(screen("✅ Всё готово", content.say("ready")))
                await menu(store, content, message, uid, state)
                if profile.get("friend_token"):
                    await show_invite(store, message, uid, profile["friend_token"])
            else:
                await message.answer(
                    "Выбери ответ кнопкой под последним вопросом. /start — начать анкету заново."
                )
        elif not store.user(uid):
            await message.answer("Начни с анкеты: /start")
        elif current == Flow.quick_set.state:
            await fast_input(store, content, message, uid, state, text)
        elif current == Flow.exercise_goal.state:
            await save_target(store, content, message, uid, state, data)
        elif current in {Flow.leaderboard_nick.state, Flow.leaderboard_weight.state}:
            await board_input(store, content, message, uid, state, current, data)
        elif current == Flow.weight.state:
            ex = content.exercises[data["exercise"]]
            if not ex["uses_weight"]:
                raise ValueError("Для этого упражнения оставь 0 кг и нажми «Далее».")
            value = numeric(text, 0.1, 1000)
            await state.update_data(weight=value)
            await reps_screen(store, content, message, state, uid)
        elif current == Flow.reps.state:
            if not text.strip().isdigit() or not 1 <= int(text) <= 50:
                raise ValueError("Введи целое число повторов от 1 до 50.")
            await confirm_set(content, message, state, uid, int(text))
        elif current == Flow.note.state:
            if not text or len(text) > 500:
                raise ValueError("Заметка — текст до 500 символов. Можно нажать «Пропустить».")
            await finish(store, content, message, uid, state, text)
        elif current == Flow.setting.state:
            field = data["setting"]
            if field == "weight":
                store.update_user(uid, weight=numeric(text, 25, 350))
            elif field == "time":
                if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", text.strip()):
                    raise ValueError("Нужно время в формате ЧЧ:ММ, например 09:30.")
                store.update_user(uid, reminder_time=text.strip())
            elif field == "timezone":
                try:
                    ZoneInfo(text.strip())
                except (ZoneInfoNotFoundError, ValueError):
                    raise ValueError("Неизвестный часовой пояс. Пример: Europe/Moscow.") from None
                store.update_user(uid, timezone=text.strip())
            else:
                raise ValueError("Используй кнопки под последним сообщением.")
            await state.clear()
            await settings(store, message, uid)
        else:
            await message.answer("Используй кнопки или /menu. /cancel — выйти из текущего диалога.")
    except ValueError as exc:
        await message.answer(screen("✏️ Проверь ввод", escape(str(exc))))
