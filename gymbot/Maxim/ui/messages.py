from __future__ import annotations

import re
from html import escape
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from aiogram.filters import CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    BufferedInputFile,
    Message,
)

from gymbot.robert.content import BRAND_DIR
from gymbot.robert.guides.library import exercise_screen

from .common import Flow, numeric, say, screen
from .companies import preview, receive_video
from .friends import show_invite
from .leaderboard import board_input
from .navigation import delete_screen, help_screen, menu, my_data, settings
from .onboarding import quiz_question
from .plans import save_input
from .targets import save_target
from .workout import confirm_set, finish, reps_screen


async def start(message: Message, state: FSMContext, command: CommandObject, store, content):
    uid = message.from_user.id
    await state.clear()
    payload = command.args or ""
    if payload.startswith(("f_", "c_")):
        token = payload[2:]
        if store.user(uid):
            if payload.startswith("c_"):
                await preview(store, message, uid, token)
            else:
                await show_invite(store, message, uid, token)
            return
        if re.fullmatch(r"[A-Za-z0-9_-]{24}", token):
            await state.update_data(invite_payload=payload)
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
        await message.answer_photo(
            BufferedInputFile(
                (BRAND_DIR / "gymbro-bot-welcome.jpg").read_bytes(),
                filename="gymbro-bot-welcome.jpg",
            ),
            caption=screen(
                "👋 GymBro Bot",
                "Твой напарник в зале: подскажет тренировку, запишет подходы и покажет прогресс.",
                "Для начала расскажи о своём опыте и цели — это займёт пару минут.",
                "<i>Анкета и тренировки сохраняются в базе бота. /privacy — о данных.</i>",
            ),
        )
        await quiz_question(content, message, state, "coach")


async def commands(message: Message, state: FSMContext, command: CommandObject, store, content):
    uid = message.from_user.id
    if command.command == "privacy":
        await message.answer(
            "<b>🔐 Твои данные</b>\n\n<b>Что хранится</b>\nTelegram ID, имя, анкета, ограничения, подходы, самочувствие и заметки. "
            "Данные находятся у владельца сервера бота в SQLite. Не пиши диагнозы и лишние личные сведения. "
            "/export — твой рост, вес и силовые показатели, /delete — удаление профиля и связанных записей после подтверждения. "
            "\n\n<b>Что видят другие</b>\nПодтверждённым друзьям видны дни в зале за неделю и пять последних тренировок с упражнениями. "
            "По ссылке компании до вступления видны имена участников. После вступления участники видят общий топ и видео, которыми поделились в этой компании. "
            "Если вступить в лидерборд, его участникам и зрителям будут видны ник и лучшие результаты. "
            "\n\n<b>Удаление</b>\nУдаление из друзей закрывает доступ к дневникам. При выходе участника из компании бот убирает его результаты и видео из этой компании. Копии сообщений в Telegram и резервные копии сервера удаляются отдельно владельцем. "
            "Бот не заменяет тренера или врача."
        )
        return
    if not store.user(uid):
        await message.answer("Сначала нажми /start и заполни анкету.")
        return
    if command.command in {"menu", "cancel"}:
        await menu(store, content, message, uid, state)
    elif command.command == "help":
        await help_screen(store, content, message, uid)
    elif command.command == "export":
        await my_data(store, content, message, uid)
    else:
        await delete_screen(message, state)


async def text_input(message: Message, state: FSMContext, store, content):
    uid = message.from_user.id
    text = message.text or ""
    current, data = await state.get_state(), await state.get_data()
    try:
        if current == Flow.quiz.state:
            step = data["step"]
            if step == "weight":
                await state.update_data(weight=numeric(text, 25, 350))
                await quiz_question(content, message, state, "height")
            elif step == "height":
                await state.update_data(height=numeric(text, 100, 250))
                profile = await state.get_data()
                store.register(uid, message.from_user.first_name, profile)
                await state.clear()
                await message.answer(screen("✅ Всё готово", say(store, content, uid, "ready")))
                await menu(store, content, message, uid, state)
                invitation = profile.get("invite_payload", "")
                if invitation.startswith("c_"):
                    await preview(store, message, uid, invitation[2:])
                elif invitation.startswith("f_"):
                    await show_invite(store, message, uid, invitation[2:])
            else:
                await message.answer(
                    "Выбери ответ кнопкой под последним вопросом. /start — начать анкету заново."
                )
        elif not store.user(uid):
            await message.answer("Начни с анкеты: /start")
        elif current == Flow.company_video.state:
            await receive_video(store, message, uid, state, data)
        elif current == Flow.exercise_goal.state:
            await save_target(store, content, message, uid, state, data)
        elif current in {Flow.leaderboard_nick.state, Flow.leaderboard_weight.state}:
            await board_input(store, content, message, uid, state, current, data)
        elif current in {Flow.edit_plan.state, Flow.meal_time.state}:
            await save_input(store, content, message, uid, state, current, data)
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
