from __future__ import annotations

from contextlib import suppress

from aiogram.exceptions import TelegramAPIError

from gymbot.gleb.core.restrictions import INDIVIDUAL_PLAN_NOTICE, requires_individual_plan
from gymbot.gleb.ui.friends import friends_action
from gymbot.gleb.ui.goals import goal_action
from gymbot.gleb.ui.leaderboard import board_action
from gymbot.robert.content import GROUP_NAMES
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
                store.update_user(uid, pain=data["pain"]) #отправили в БД
                await message.answer(content.say("pain_saved")) #сообщение по базе
                await training(store, content, message, uid, state) #учли при выборе тренировок

        elif action == "pain:none": #ничего не болит
            await state.update_data(pain=[]) #обновляем БД
            await pain_screen(content, message, state) #обновили меню

        elif action.startswith("pain:toggle:"):
            zone = action.removeprefix("pain:toggle:") #понимаем что болит ч/з кнопку, которую нажали ( pain:toggle:knee - возьмем колено)
            selected = toggle_choice(data["pain"], zone) # добавляем то, что выбрали
            await state.update_data(pain=selected) # обновляем
            await pain_screen(content, message, state)

        #обработка всех нажатий кнопок

        elif action.startswith(("exercise:", "video:")): #для видосов
            await exercise_action(store, content, message, uid, action)

        elif not user:
            await message.answer("Сначала заполни анкету: /start")

        elif action.startswith("about:"):#для кнопки об авторах
            await state.clear() #сбросили текущий диалог
            await authors_action(content, message, action)


        elif action.startswith("guide:"):#для гайдов
            await state.clear()
            await guide_action(content, message, action)

        elif action.startswith("channels:"):#для каналов изв людей
            await state.clear()
            await channels_action(content, message, action)

        elif action.startswith("level:"):# для тек уровня
            await level_action(store, content, message, uid, state, action)

        elif action.startswith("friend:"): #для списка друзей
            await state.clear()
            await friends_action(store, content, message, uid, action)

            if action.startswith("friend:accept:"):
                await menu(store, content, message, uid, state)

        elif action.startswith("goal:"): # для установки целей
            await goal_action(store, message, uid, action)

        elif action.startswith("board:"): # лидерборд
            await board_action(store, content, message, uid, state, action)

        elif action.startswith("food:"): #питание
            await state.clear()
            await nutrition_action(store, content, message, uid, action)

        elif action.startswith("supp:"): #спортпит
            await state.clear()
            await supplement_action(store, message, uid, action)

        elif action.startswith("star:"): #тренировки звезд
            await celebrity_action(store, content, message, uid, state, action)

        elif action.startswith("warm:"): #для разминки
            if requires_individual_plan(user["pain"]):
                raise ValueError(INDIVIDUAL_PLAN_NOTICE) #ошибка, т.к. есть ограничения
            await warmup_action(message, state, action)

        elif action.startswith("today:"): #рандомная тренировка
            await today_action(store, content, message, uid, state, action)

        elif action.startswith("history:"):#история упражнений
            await state.clear()
            await history_action(store, content, message, uid, action)

        elif action.startswith("target:"): #цель
            await target_action(store, content, message, uid, state, action)

        elif action.startswith("nav:"): #переход между разделами
            await open_menu_page(store, content, message, uid, state, action)

        elif action.startswith("group:"):
            upr = action.removeprefix("group:")
            rows = [] # для добавления кнопок

            for key, exercise in content.exercises.items(): #перебираем все упражнения key - код упражнения, exercise - словарь с его данными
                if exercise["group"] != upr:
                    continue

                name = exercise["name"]
                delaem = "exercise:" + key
                button = (name, delaem) # что будет делать кнопка
                row = [button]
                rows.append(row)

            back = ("← Группы", "nav:library") # создаем текст для секции кнопки, чтобы вернуться
            row2 = [back]
            rows.append(row2)

            title = GROUP_NAMES[upr] # берем название словаря
            markup = keyboard(rows) #добавялем кнопку
            await message.answer(title, reply_markup=markup)


        elif action == "begin": # начало тренировки
            trenya = plan(store, content, uid) # подбираем тренировку из базы
            key = trenya[0]
            exercises = trenya[2]
            if not exercises:
                raise ValueError("С учётом ограничений нет доступных упражнений.") # выбрасываем исключение
            store.start_workout(uid, key) # отправляем тренировку из sql
            await training(store, content, message, uid, state)

        elif action.startswith(("fast:", "log:", "repeat:")): # записать подход, повторить
            await fast_action(store, content, message, uid, state, action)

        elif action == "cancel_empty": # для отмены тренировки, в которой не было упражнений
            store.cancel_empty(uid)
            await menu(store, content, message, uid, state) #показываем главное меню

        elif action == "finish":
            await finish(store, content, message, uid, state)

        elif action.startswith("settings:"): #настройки
            await open_setting(store, message, uid, state, action)

        elif action.startswith("day:"):# для выбора дня недели
            day = int(action.removeprefix("day:"))
            vibrannie = toggle_choice(data["weekdays"], day)# добавляем день, если он еще не выбран
            await state.update_data(weekdays=vibrannie)
            await weekday_screen(message, state)

        elif action == "days_done":
            weekdays = data["weekdays"]
            if not weekdays:
                raise ValueError("Выбери хотя бы один день.")
            days = len(weekdays)
            store.update_user(uid, weekdays=weekdays, days=days)
            await state.clear()
            await settings(store, message, uid)

        elif action == "delete_profile":
            store.delete_user(uid)
            await state.clear()
            await message.answer(
                "Профиль и связанные записи удалены. Начать заново: /start"
            )
        else:
            raise ValueError("Кнопка устарела. Открой /menu.")

    except (ValueError, KeyError) as exc:
        error = str(exc)
        await message.answer(error, parse_mode=None)
        return

    #Для удаления предыдущих сообщений
    if message.from_user and message.from_user.id == query.bot.id: # если предыдущее сообщение отправил бот будем его удалять
        with suppress(TelegramAPIError): # если будет ошибка при удалении скипаем её
            await message.delete() # удаляем старое сообщение


def toggle_choice(choices, value): # функция для меню где что-то отмечаем, обновляет это меню
    copy = list(choices) # копируем список для безопасности
    if value in copy: # соответственно если номер кнопки есть в списке удаляем его, если нет то добавляем
        copy.remove(value)
    else:
        copy.append(value)
    return sorted(copy)


async def open_menu_page(store, content, message, uid, state, action):#открываем нужный экран по нажатию
    await state.clear()
    check = action.removeprefix("nav:") # смотрим, что попросили открыть
    if check == "menu":
        await menu(store, content, message, uid, state)

    elif check in {"workouts", "results", "knowledge", "community"}:
        await menu_section(store, message, uid, check) # показываем, что открыть в меню

    elif check == "quickstart":
        await quickstart(store, message, uid)

    elif check == "train":
        await training(store, content, message, uid, state)

    elif check == "summary": # итог тренировки
        await summary_screen(store, content, message, uid, store.workout_summary(uid))

    elif check == "metrics":
        await metrics_screen(message)

    elif check == "library":
        glav = "🏋️ Упражнения"
        opisanie = "Выбери группу мышц. В карточке найдёшь технику, подсказки и свой прогресс."
        text = screen(glav, opisanie) #соединяем в одно

        rows = []
        for key, name in GROUP_NAMES.items(): # перебираем все упражнения
            name1 = "group:" + key
            button = (name, name1) # что получит бот
            row = [button]
            rows.append(row) # добавляем в общий ряд

        row2 = home_button() # настала пора возвращаться домой
        rows.append(row2)

        markup = keyboard(rows)
        await message.answer(text, reply_markup=markup)

    elif check == "ranks":
        ending = store.completed_count(uid) # ckok trenirovok iz sql
        text = rank_text(ending) #текст и ранг для его количества тренировок
        row = home_button()
        markup = keyboard([row]) # кнопка возврата в меню
        await message.answer(text, reply_markup=markup)

    elif check == "progress":
        weeks = store.weekly_stats(uid) # берем количество недель из sql
        lines = []

        for week in weeks:
            count = week["count"] # заносим в словарь данные за неделю
            if count == 0:
                continue

            first_day = week["week"] # первый день недели
            kg = week["volume"] # считает тоннаж
            volume = int(kg)

            line = f"{first_day} · занятий: {count} · {volume} кг·повт."
            lines.append(line)

        if lines:
            description = "\n".join(lines)#красивенько делаем по строкам каждаяя на новой
        else:
            description = "Пока нет завершённых тренировок."

        title = "📈 Прогресс по неделям"
        text = screen(title, description)

        history_button = ("История упражнения", "history:choose")
        history_row = [history_button]
        row = home_button()

        rows = [history_row, row]
        markup = keyboard(rows)

        await message.answer(text, reply_markup=markup)

    elif check == "pain":
        user = store.user(uid) # берем данные из скбюл
        await state.set_data({"pain": user["pain"], "pain_context": "settings"}) # сохраняем то, что изначально есть
        await pain_screen(content, message, state)

    elif check == "settings":
        await settings(store, message, uid)

    elif check == "help":
        await help_screen(store, content, message, uid)

    else:
        raise ValueError("Кнопка устарела. Открой /menu.")


async def open_setting(store, message, uid, state, action): # открываем настройки для изменения данных
    user = store.user(uid) # берем данные чела из скбюл
    field = action.removeprefix("settings:") # понимаем какую секцию брать
    await state.clear()
    if field == "toggle":
        #вкл/выкл напоминания
        current_reminders = user["reminders"]

        if current_reminders == 1:
            new_reminders = 0
        else:
            new_reminders = 1

        store.update_user(uid, reminders=new_reminders)
        await settings(store, message, uid)

    elif field == "delete":
        await delete_screen(message, state)

    elif field in {"weight", "time", "timezone", "weekdays"}:
        await state.set_state(Flow.setting)

        saved_days = user["weekdays"]
        dialog_data = {
            "setting": field,
            "weekdays": saved_days,
        } # на всякий случай сохраняем данные до изменений
        await state.set_data(dialog_data)

        prompts = {
            "weight": "Введи актуальный вес тела в кг (25–350).",
            "time": "Время напоминания в формате ЧЧ:ММ, например 18:30.",
            "timezone": "Введи часовой пояс IANA, например Europe/Moscow или Asia/Yekaterinburg.",
        }

        if field == "weekdays":
            await weekday_screen(message, state)
        else:
            text = prompts[field]
            row = home_button()
            markup = keyboard([row])
            await message.answer(text, reply_markup=markup)
    else:
        raise ValueError("Кнопка устарела. Открой /menu.")
