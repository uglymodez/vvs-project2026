from __future__ import annotations

import secrets
from contextlib import suppress
from html import escape

from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    Message,
)

from gymbot.gleb.core import utcnow
from gymbot.gleb.core.restrictions import INDIVIDUAL_PLAN_NOTICE, exercise_available, requires_individual_plan
from gymbot.gleb.ui.friends import friends_action
from gymbot.gleb.ui.goals import goal_action
from gymbot.gleb.ui.leaderboard import board_action
from gymbot.robert.content import GROUP_NAMES, PAIN_NAMES, format_workout_number
from gymbot.robert.ui.authors import authors_action
from gymbot.robert.ui.celebrity import celebrity_action
from gymbot.robert.ui.channels import channels_action
from gymbot.robert.ui.guides import guide_action
from gymbot.robert.ui.history import history_action
from gymbot.robert.ui.levels import level_action
from gymbot.robert.ui.library import exercise_action
from gymbot.robert.ui.nutrition import nutrition_action
from gymbot.robert.ui.onboarding import onboarding_options, onboarding_order, onboarding_question, pain_screen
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
from .workout import (
    confirm_set,
    finish,
    reps_screen,
    summary_screen,
    training,
    weight_screen,
)


async def callback(query: CallbackQuery, state: FSMContext, store, content):
    await query.answer()
    if not isinstance(query.message, Message):
        return
    message, uid, action = query.message, query.from_user.id, query.data or ""
    current, data = await state.get_state(), await state.get_data()
    user = store.user(uid)
    try:
        if action.startswith("q:"):
            _, step, value = action.split(":", 2)
            if current != Flow.onboarding.state or data.get("step") != step or step not in onboarding_options:
                raise ValueError("Этот вопрос уже закрыт. Продолжи с последнего сообщения или нажми /start.")
            if value not in dict(onboarding_options[step]):
                raise ValueError("Неизвестный вариант ответа.")
            await state.update_data(**{step: int(value) if step == "days" else value})
            await onboarding_question(content, message, state, onboarding_order[onboarding_order.index(step) + 1])
        elif action.startswith("pain:"):
            if current != Flow.pain.state:
                raise ValueError("Открой режим «Болит» заново.")
            if action == "pain:none":
                await state.update_data(pain=[])
                await pain_screen(content, message, state)
            elif action.startswith("pain:toggle:"):
                key = action.split(":")[-1]
                if key not in PAIN_NAMES:
                    raise ValueError("Неизвестная зона.")
                selected = set(data["pain"])
                selected.symmetric_difference_update({key})
                await state.update_data(pain=sorted(selected))
                await pain_screen(content, message, state)
            elif action == "pain:done":
                if data["pain_context"] == "onboarding":
                    await onboarding_question(content, message, state, "goal")
                else:
                    selected = data["pain"]
                    store.update_user(
                        uid,
                        pain=selected,
                        pain_since=(utcnow() if selected else None)
                        if set(selected) != set(user["pain"])
                        else user["pain_since"],
                    )
                    await message.answer(content.say("pain_saved"))
                    await training(store, content, message, uid, state)
            else:
                raise ValueError("Кнопка устарела. Открой /menu.")
        elif not user:
            if action.startswith(("exercise:", "video:")):
                await exercise_action(store, content, message, uid, action)
            else:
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
            group = action.split(":", 1)[1]
            if group not in GROUP_NAMES:
                raise ValueError("Неизвестная группа.")
            await message.answer(
                GROUP_NAMES[group],
                reply_markup=keyboard(
                    [
                        [(ex["name"], "exercise:" + key)]
                        for key, ex in content.exercises.items()
                        if ex["group"] == group
                    ]
                    + [[("← Группы", "nav:library")]]
                ),
            )
        elif action.startswith(("exercise:", "video:")):
            # Просмотр техники не сбрасывает выбранное упражнение и ввод подхода.
            await exercise_action(store, content, message, uid, action)
        elif action == "begin":
            key, _, exercises, _ = plan(store, content, uid)
            if not exercises:
                raise ValueError("С учётом ограничений нет доступных упражнений.")
            store.start_workout(uid, key)
            await training(store, content, message, uid, state)
        elif action.startswith(("fast:", "repeat:")):
            await fast_action(store, content, message, uid, state, action)
        elif action.startswith("log:"):
            key = action.split(":", 1)[1]
            if key not in content.exercises:
                raise ValueError("Неизвестное упражнение.")
            ex = content.exercises[key]
            if not exercise_available(ex, user["location"], user["pain"]):
                raise ValueError("Упражнение сейчас недоступно с учётом места и ограничений.")
            if not store.active(uid):
                store.start_workout(uid, plan(store, content, uid)[0])
            last = store.one(
                "SELECT weight FROM sets WHERE user_id=? AND exercise=? ORDER BY id DESC LIMIT 1",
                (uid, key),
            )
            await state.set_data(
                {
                    "exercise": key,
                    "weight": last["weight"] if last else (10.0 if ex["uses_weight"] else 0.0),
                    "token": secrets.token_hex(12),
                }
            )
            await weight_screen(store, content, message, state, uid)
        elif action.startswith(("w:", "r:", "save:", "backweight:", "again:")):
            await handle_set_button(store, content, message, uid, state, action)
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
                        [(str(i), f"well:{active['id']}:{i}") for i in range(1, 6)],
                        [("← Тренировка", "nav:train")],
                    ]
                ),
            )
        elif action.startswith("well:"):
            _, workout, value = action.split(":")
            if current != Flow.wellbeing.state or int(workout) != data.get("workout_id"):
                raise ValueError("Эта оценка уже закрыта.")
            score = int(value)
            if not 1 <= score <= 5:
                raise ValueError("Самочувствие: 1–5.")
            await state.update_data(wellbeing=score)
            await state.set_state(Flow.note)
            await message.answer(
                screen(
                    "📝 Заметка о тренировке",
                    content.say("note"),
                    "<i>До 500 символов. Можно пропустить.</i>",
                ),
                reply_markup=keyboard([[("Пропустить", f"skip_note:{workout}")]]),
            )
        elif action.startswith("skip_note"):
            if current != Flow.note.state or action != f"skip_note:{data.get('workout_id')}":
                raise ValueError("Эта тренировка уже закрыта.")
            await finish(store, content, message, uid, state, "")
        elif action.startswith("settings:"):
            await open_setting(store, message, uid, state, action)
        elif action.startswith("day:") or action == "days_done":
            if current != Flow.setting.state or data.get("setting") != "weekdays":
                raise ValueError("Открой настройку расписания заново.")
            selected = set(data["weekdays"])
            if action == "days_done":
                if not selected:
                    raise ValueError("Выбери хотя бы один день.")
                store.update_user(uid, weekdays=sorted(selected), days=len(selected))
                await state.clear()
                await settings(store, message, uid)
            else:
                index = int(action.split(":")[1])
                if not 0 <= index <= 6:
                    raise ValueError("Неизвестный день.")
                selected.symmetric_difference_update({index})
                await state.update_data(weekdays=sorted(selected))
                await weekday_screen(message, state)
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


async def open_menu_page(store, content, message, uid, state, action):
    user = store.user(uid)
    await state.clear()
    page = action.split(":", 1)[1]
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
        await state.set_state(Flow.pain)
        await state.set_data({"pain": user["pain"], "pain_context": "settings"})
        await pain_screen(content, message, state)
    elif page == "settings":
        await settings(store, message, uid)
    elif page == "help":
        await help_screen(store, content, message, uid)
    else:
        raise ValueError("Кнопка устарела. Открой /menu.")


async def handle_set_button(store, content, message, uid, state, action):
    data = await state.get_data()
    current = await state.get_state()
    user = store.user(uid)
    parts = action.split(":")
    if parts[1] != data.get("token"):
        raise ValueError("Эта кнопка устарела. Используй последнее сообщение или открой тренировку.")
    prefix = parts[0]
    if prefix == "w" and current == Flow.weight.state:
        value = parts[2]
        if value == "ok":
            if content.exercises[data["exercise"]]["uses_weight"] and data["weight"] <= 0:
                raise ValueError("Укажи рабочий вес больше нуля.")
            await reps_screen(store, content, message, state, uid)
        else:
            if value == "+":
                weight = data["weight"] + 2.5
            elif value == "-":
                weight = data["weight"] - 2.5
            else:
                weight = float(value)
            await state.update_data(weight=max(0.0, min(1000.0, weight)))
            await weight_screen(store, content, message, state, uid)
    elif prefix == "r" and current == Flow.reps.state:
        reps = int(parts[2])
        if not 1 <= reps <= 50:
            raise ValueError("От 1 до 50 повторов.")
        await confirm_set(content, message, state, uid, reps)
    elif prefix == "backweight" and current in {Flow.reps.state, Flow.confirm.state}:
        await weight_screen(store, content, message, state, uid)
    elif prefix == "save" and current == Flow.confirm.state:
        ex = content.exercises[data["exercise"]]
        result = store.add_set(uid, ex, data["weight"], data["reps"], data["token"])
        if result["duplicate"]:
            raise ValueError("Этот подход уже записан.")
        await state.set_state(Flow.after_set)
        text = screen("✅ Подход сохранён", content.say("set_saved", rest=ex["rest_seconds"]))
        if result["epley"] is not None:
            text += f"\n\n1RM Эпли: <b>{result['epley']:.1f} кг</b>\nБржицки: {result['brzycki']:.1f} кг"
            text += f"\nОтносительная сила: {result['epley'] / user['weight']:.2f} веса тела"
            if result["pr"]:
                text += "\n" + content.say("pr")
        else:
            text += "\nОценку 1RM считаем при 1–12 повторениях с внешним весом."
        if result["reached_goal"]:
            text += "\n🎯 Личная цель выполнена!"
        await message.answer(
            text,
            reply_markup=keyboard(
                [
                    [("Ещё подход", "again:" + data["token"])],
                    [("Другое упражнение", "nav:train")],
                    [("✅ Закончить", "finish")],
                ]
            ),
        )
    elif prefix == "again" and current == Flow.after_set.state:
        await state.update_data(token=secrets.token_hex(12))
        await weight_screen(store, content, message, state, uid)
    else:
        raise ValueError("Шаг уже закрыт. Используй последнюю кнопку или /menu.")


async def open_setting(store, message, uid, state, action):
    user = store.user(uid)
    field = action.split(":", 1)[1]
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
