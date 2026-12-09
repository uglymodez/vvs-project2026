from __future__ import annotations

from contextlib import suppress
from html import escape

from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from gymbot.gleb.core import utcnow
from gymbot.gleb.core.restrictions import INDIVIDUAL_PLAN_NOTICE, requires_individual_plan
from gymbot.gleb.ui.friends import friends_action
from gymbot.gleb.ui.goals import goal_action
from gymbot.gleb.ui.leaderboard import board_action
from gymbot.robert.content import GROUP_NAMES, format_workout_number
from gymbot.robert.ui.authors import authors_action
from gymbot.robert.ui.celebrity import celebrity_action
from gymbot.robert.ui.channels import channels_action
from gymbot.robert.ui.guides import guide_action
from gymbot.robert.ui.history import history_action
from gymbot.robert.ui.levels import level_action
from gymbot.robert.ui.library import exercise_action
from gymbot.robert.ui.nutrition import nutrition_action
from gymbot.robert.ui.supplements import supplement_action
from gymbot.robert.ui.targets import target_action
from gymbot.robert.ui.today import today_action
from gymbot.robert.ui.warmup import warmup_action

from .common import Flow, home_button, keyboard, plan, rank_text, screen
from .fast_log import fast_action
from .navigation import (
    delete_screen,
    help_screen,
    menu,
    menu_section,
    metrics_screen,
    quickstart,
    settings,
    weekday_screen,
)
from .onboarding import onboarding_order, onboarding_question, pain_screen
from .workout import finish, summary_screen, training


async def callback(query, state, store, content): # обработчик нажатия
    await query.answer()
    message = query.message # кнопка у сообщения
    uid = query.from_user.id # tg id
    action = query.data # действие, нажатй  кнопки
    current = await state.get_state() # состояние диалога
    data = await state.get_data() #словарь диалога
    user = store.user(uid) # работа с sql, ищем там чела с таким айди
    try:
        if current == Flow.onboarding.state: # случай заполнения анкеты
            step = data["step"] # смотрим на номер вопроса

            if step == "days":
                value = int(action)
            else:
                value = action

            data[step] = value  # добавляем ответ в словарь
            await state.set_data(data)  # сохраняем обновлённый словарь

            position = onboarding_order.index(step)
            next_step = onboarding_order[position + 1] # переход к некст вопросу в анкете

            await onboarding_question(content, message, state, next_step) # некст вопрос
        elif action == "pain:done":
            if data["pain_context"] == "onboarding": # условие заполнения анкеты
                await onboarding_question(content, message, state, "goal") # если вс чилл переходим к нест щагу
            else:
                pick = data["pain"]
                pain_since = user["pain_since"]
                if set(pick) != set(user["pain"]): #превращаем список во множество для сравнения
                    if pick:
                        pain_since = utcnow()
                    else:
                        pain_since = None
                store.update_user(uid, pain=pick, pain_since=pain_since)
                await message.answer(content.say("pain_saved"))
                await training(store, content, message, uid, state)
        elif action == "pain:none":
            await state.update_data(pain=[])
            await pain_screen(content, message, state)
        elif action.startswith("pain:toggle:"):
            zone = action.removeprefix("pain:toggle:")
            await state.update_data(pain=toggle_choice(data["pain"], zone))
            await pain_screen(content, message, state)
        elif action.startswith(("exercise:", "video:")):
            await exercise_action(store, content, message, uid, action)
        elif not user:
            await message.answer("Сначала заполни анкету: /start")
        elif action.startswith("about:"):
            await state.clear()
            await authors_action(content, message, action)
        elif action.startswith("guide:"):
            await state.clear()
            await guide_action(content, message, action)
        elif action.startswith("channels:"):
            await state.clear()
            await channels_action(content, message, action)
        elif action.startswith("level:"):
            await level_action(store, content, message, uid, state, action)
        elif action.startswith("friend:"):
            await state.clear()
            await friends_action(store, content, message, uid, action)
        elif action.startswith("goal:"):
            await goal_action(store, message, uid, action)
        elif action.startswith("board:"):
            await board_action(store, content, message, uid, state, action)
        elif action.startswith("food:"):
            await state.clear()
            await nutrition_action(store, content, message, uid, action)
        elif action.startswith("supp:"):
            await state.clear()
            await supplement_action(store, message, uid, action)
        elif action.startswith("star:"):
            await celebrity_action(store, content, message, uid, state, action)
        elif action.startswith("warm:"):
            if requires_individual_plan(user["pain"]):
                raise ValueError(INDIVIDUAL_PLAN_NOTICE)
            await warmup_action(message, state, action)
        elif action.startswith("today:"):
            await today_action(store, content, message, uid, state, action)
        elif action.startswith("history:"):
            await state.clear()
            await history_action(store, content, message, uid, action)
        elif action.startswith("target:"):
            await target_action(store, content, message, uid, state, action)
        elif action.startswith("nav:"):
            await open_menu_page(store, content, message, uid, state, action)
        elif action.startswith("group:"):
            group = action.removeprefix("group:")
            rows = []
            for key, exercise in content.exercises.items():
                if exercise["group"] == group:
                    rows.append([(exercise["name"], "exercise:" + key)])
            rows.append([("← Группы", "nav:library")])
            await message.answer(GROUP_NAMES[group], reply_markup=keyboard(rows))
        elif action == "begin":
            workout_plan = plan(store, content, uid)
            key = workout_plan[0]
            exercises = workout_plan[2]
            if not exercises:
                raise ValueError("С учётом ограничений нет доступных упражнений.")
            store.start_workout(uid, key)
            await training(store, content, message, uid, state)
        elif action.startswith(("fast:", "log:", "repeat:")):
            await fast_action(store, content, message, uid, state, action)
        elif action == "cancel_empty":
            store.cancel_empty(uid)
            await menu(store, content, message, uid, state)
        elif action == "finish":
            active = store.active(uid)
            if not active or not store.one("SELECT id FROM sets WHERE workout_id=?", (active["id"],)):
                raise ValueError("Сначала запиши хотя бы один подход.")
            await state.set_state(Flow.wellbeing)
            await state.set_data({"workout_id": active["id"]})
            await message.answer(
                screen("🌿 Как ты после тренировки?", content.say("finish")),
                reply_markup=keyboard(
                    [
                        [(str(i), str(i)) for i in range(1, 6)],
                        [("← Тренировка", "nav:train")],
                    ]
                ),
            )
        elif current == Flow.wellbeing.state and action.isdigit():
            await state.update_data(wellbeing=int(action))
            await state.set_state(Flow.note)
            await message.answer(
                screen(
                    "📝 Заметка о тренировке",
                    content.say("note"),
                    "<i>До 500 символов. Можно пропустить.</i>",
                ),
                reply_markup=keyboard([[("Пропустить", "skip_note")]]),
            )
        elif action == "skip_note":
            await finish(store, content, message, uid, state, "")
        elif action.startswith("settings:"):
            await open_setting(store, message, uid, state, action)
        elif action.startswith("day:"):
            day = int(action.removeprefix("day:"))
            await state.update_data(weekdays=toggle_choice(data["weekdays"], day))
            await weekday_screen(message, state)
        elif action == "days_done":
            weekdays = data["weekdays"]
            if not weekdays:
                raise ValueError("Выбери хотя бы один день.")
            store.update_user(uid, weekdays=weekdays, days=len(weekdays))
            await state.clear()
            await settings(store, message, uid)
        elif action.startswith("delete_confirm:"):
            if (
                current != Flow.setting.state
                or data.get("setting") != "delete"
                or action.split(":")[1] != data.get("delete_token")
            ):
                raise ValueError("Подтверждение устарело. Используй /delete.")
            store.delete_user(uid)
            await state.clear()
            await message.answer("Профиль и связанные записи удалены. Начать заново: /start")
        else:
            raise ValueError("Кнопка устарела. Открой /menu.")
    except (ValueError, KeyError) as exc:
        await message.answer(screen("💬 Подсказка", escape(str(exc))))
        return

    # Новый экран уже отправлен. Telegram может запретить удаление старого сообщения.
    if message.from_user and message.from_user.id == query.bot.id:
        with suppress(TelegramAPIError):
            await message.delete()


def toggle_choice(choices, value):
    selected = list(choices)
    if value in selected:
        selected.remove(value)
    else:
        selected.append(value)
    return sorted(selected)


async def open_menu_page(store, content, message, uid, state, action):
    await state.clear()
    page = action.removeprefix("nav:")
    if page == "menu":
        await menu(store, content, message, uid, state)
    elif page in {"workouts", "results", "knowledge", "community"}:
        await menu_section(store, message, uid, page)
    elif page == "quickstart":
        await quickstart(store, message, uid)
    elif page == "train":
        await training(store, content, message, uid, state)
    elif page == "summary":
        await summary_screen(store, content, message, uid, store.workout_summary(uid))
    elif page == "metrics":
        await metrics_screen(message)
    elif page == "library":
        await message.answer(
            screen(
                "🏋️ Упражнения", "Выбери группу мышц. В карточке найдёшь технику, подсказки и свой прогресс."
            ),
            reply_markup=keyboard(
                [[(name, "group:" + key)] for key, name in GROUP_NAMES.items()] + [home_button()]
            ),
        )
    elif page == "ranks":
        await message.answer(rank_text(store.completed_count(uid)), reply_markup=keyboard([home_button()]))
    elif page == "progress":
        lines = [
            f"{week['week']} · занятий: {week['count']} · {format_workout_number(week['volume'])} кг·повт."
            for week in store.weekly_stats(uid) if week["count"]
        ]
        await message.answer(
            screen("📈 Прогресс по неделям", "\n".join(lines) or "Пока нет завершённых тренировок."),
            reply_markup=keyboard([[("История упражнения", "history:choose")], home_button()]),
        )
    elif page == "pain":
        user = store.user(uid)
        await state.set_state(Flow.pain)
        await state.set_data({"pain": user["pain"], "pain_context": "settings"})
        await pain_screen(content, message, state)
    elif page == "settings":
        await settings(store, message, uid)
    elif page == "help":
        await help_screen(store, content, message, uid)
    else:
        raise ValueError("Кнопка устарела. Открой /menu.")


async def open_setting(store, message, uid, state, action):
    user = store.user(uid)
    field = action.removeprefix("settings:")
    await state.clear()
    if field == "toggle":
        store.update_user(uid, reminders=int(not user["reminders"]))
        await settings(store, message, uid)
    elif field == "delete":
        await delete_screen(message, state)
    elif field in {"weight", "time", "timezone", "weekdays"}:
        await state.set_state(Flow.setting)
        await state.set_data({"setting": field, "weekdays": user["weekdays"]})
        prompts = {
            "weight": "Введи актуальный вес тела в кг (25–350).",
            "time": "Время напоминания в формате ЧЧ:ММ, например 18:30.",
            "timezone": "Введи часовой пояс IANA, например Europe/Moscow или Asia/Yekaterinburg.",
        }
        if field == "weekdays":
            await weekday_screen(message, state)
        else:
            await message.answer(prompts[field], reply_markup=keyboard([home_button()]))
    else:
        raise ValueError("Кнопка устарела. Открой /menu.")
