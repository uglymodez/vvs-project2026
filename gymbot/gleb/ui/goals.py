#ОТОБРАЖАЕТ СОВМЕСТНЫЕ ЦЕЛИ И ПРОГРЕСС ДРУЗЕЙ, ОТПРАВЛЯЕТ ПРЕДЛОЖЕНИЯ О СОЗДАНИИ ЦЕЛЕЙ
from datetime import date, timedelta  #для работы с датами
from html import escape  #защищаем разметку сообщений

#ошибки при работе с телеграмом
from aiogram.exceptions import TelegramAPIError

#берем внутреннюю логику друзей и общих целей
from gymbot.gleb.core import friends, goals

#берем готовые функции для интерфейса
from gymbot.maxim.ui.common import keyboard, screen


#делаем красивое отображение периода действия цели
def period(goal):

    #переводим строку из бд обратно в дату
    start = date.fromisoformat(goal["week_start"])

    #прибавляем 6 дней к понедельнику получаем воскресенье
    end = start + timedelta(days=6)

    #оставляем только день и месяц
    start_text = start.strftime("%d.%m")
    end_text = end.strftime("%d.%m")

    #возвращаем период типа 07.12–13.12
    return start_text + "–" + end_text


#считаем прогресс двух друзей
def score(store, goal):

    #сколько дней каждый чел должен сходить в зал
    target = goal["target"]

    #сюда складываем результаты челов
    lines = []

    #колво челов которые выполнили цель
    completed = 0

    #создаем список айди двух друзей
    members = [goal["first_id"], goal["second_id"]]

    #перебираем обоих челов
    for member in members:

        #считаем сколько дней чел ходил в зал
        days = friends.gym_days(
            store, member, goal["week_start"]
        )

        #достаем имя чела из бд
        user = store.user(member)
        name = escape(user["name"])

        #min берет меньшее из двух чисел
        #чтобы вместо 4/3 показывать 3/3
        result = min(days, target)

        #добавляем результат чела в список
        lines.append(f"{name} {result}/{target}")

        #если чел выполнил цель увеличиваем счетчик
        if days >= target:
            completed += 1

    #если оба чела выполнили цель
    if completed == 2:
        lines.append("✅ Цель выполнена!")

    #соединяем результаты в одну строку
    #например Глеб 2/3 · Максим 3/3
    return " · ".join(lines)


#создаем сообщение с предложением общей цели
def invitation(store, goal):

    #достаем айди чела который предложил цель
    sender = goal["sender"]

    #достаем его данные
    user = store.user(sender)
    name = escape(user["name"])

    #получаем период действия цели
    dates = period(goal)

    #колво посещений зала и айди цели
    target = goal["target"]
    goal_id = goal["id"]

    #создаем текст предложения
    text = screen(
        "🤝 Совместная цель",
        f"{name} предлагает совместную цель на <b>{dates}</b>.",
        f"🎯 Дней в зале для каждого: <b>{target}</b>",
        "<i>Учитываются завершённые тренировки с понедельника.</i>"
    )

    #создаем кнопки принятия и отклонения цели
    rows = [
        [
            ("Принять цель", f"goal:accept:{goal_id}"),
            ("Отклонить", f"goal:decline:{goal_id}")
        ]
    ]

    #возвращаем текст сообщения и кнопки
    return text, rows


#показываем экран совместной цели
#uid это наш айди, other это айди друга
#notice это дополнительное сообщение
async def show_goal(store, message, uid, other, notice=""):

    #чекаем есть ли у челов общая цель
    goal = goals.current(store, uid, other)

    #достаем имя друга
    user = store.user(other)
    name = escape(user["name"])

    #если общей цели пока нет
    if not goal:

        #предлагаем челу создать цель
        text = screen(
            "🤝 Совместная цель",
            f"Твой напарник: <b>{name}</b>",
            "Сколько разных дней на этой неделе каждый из вас сходит в зал?"
        )

        #создаем кнопки выбора колва дней
        buttons = []

        #можно выбрать 1 2 или 3 дня
        for number in (1, 2, 3):

            #текст который будет написан на кнопке
            button_text = str(number)

            #команда которую получит бот
            action = f"goal:set:{other}:{number}"

            buttons.append((button_text, action))

        #все три кнопки будут в одном ряду
        rows = [buttons]

    #если цель уже приняли
    elif goal["accepted"]:

        #получаем период и прогресс челов
        dates = period(goal)
        result = score(store, goal)

        #показываем текущий прогресс
        text = screen(
            "🤝 Совместная цель",
            f"<b>{dates}</b>",
            result
        )

        #кнопка для обновления прогресса
        rows = [
            [("Обновить счёт", f"goal:open:{other}")]
        ]

    #если мы сами предложили цель но друг еще не ответил
    elif uid == goal["sender"]:

        dates = period(goal)
        target = goal["target"]

        text = screen(
            "⏳ Предложение отправлено",
            f"Цель с <b>{name}</b> на {dates}.",
            f"Дней в зале для каждого: <b>{target}</b>. Ждём ответа."
        )

        #можно проверить ответ друга
        rows = [
            [("Проверить ответ", f"goal:open:{other}")]
        ]

    #если друг предложил нам цель
    else:

        #получаем сообщение и кнопки принятия цели
        text, rows = invitation(store, goal)

    #добавляем кнопку возврата в дневник друга
    rows.append(
        [("← Дневник друга", f"friend:view:{other}")]
    )

    #если есть дополнительное сообщение добавляем его сверху
    if notice:
        text = notice + "\n\n" + text

    #отправляем сообщение вместе с кнопками
    await message.answer(
        text,
        reply_markup=keyboard(rows)
    )


#обрабатываем нажатия кнопок в разделе общих целей
async def goal_action(store, message, uid, action):

    #разбиваем команду по двоеточиям
    #например goal:set:123:3
    parts = action.split(":")

    #достаем тип действия
    kind = parts[1]

    #для создания цели должно быть 4 части команды
    #для остальных действий 3
    if kind == "set":
        expected = 4
    else:
        expected = 3

    #чекаем колво частей команды
    if len(parts) != expected:
        raise ValueError("Кнопка устарела. Открой раздел «Друзья».")

    #isascii чекает что символы входят в ASCII
    #isdecimal чекает что строка состоит из десятичных цифр
    #вместе они не дают передать посторонние символы
    if not parts[2].isascii() or not parts[2].isdecimal():
        raise ValueError("Кнопка устарела. Открой раздел «Друзья».")

    #переводим третью часть команды в целое число
    #это айди друга или айди цели
    number = int(parts[2])

    #чекаем допустимые пределы айди
    if not 0 < number < 2**63:
        raise ValueError("Кнопка устарела. Открой раздел «Друзья».")

    #если чел хочет открыть общую цель
    if kind == "open":

        await show_goal(store, message, uid, number)

    #если чел хочет создать общую цель
    elif kind == "set":

        #четвертая часть команды это колво дней
        target = int(parts[3])

        #создаем цель через core/goals.py
        goal = goals.propose(store, uid, number, target)

        #получаем текст и кнопки предложения
        text, rows = invitation(store, goal)

        #пытаемся отправить предложение другу
        try:

            #send_message отправляет сообщение по айди чела
            await message.bot.send_message(
                number,
                text,
                reply_markup=keyboard(rows)
            )

            notice = "Бот отправил предложение другу."

        #если телеграм не смог доставить сообщение
        except TelegramAPIError:

            notice = (
                "Уведомление доставить не удалось. "
                "Друг может принять цель в твоём дневнике."
            )

        #показываем создателю состояние цели
        await show_goal(store, message, uid, number, notice)

    #если чел принимает или отклоняет цель
    elif kind in ("accept", "decline"):

        #определяем какое действие выбрал чел
        if kind == "accept":
            accepted = True
            notice = "Вы приняли цель!"
        else:
            accepted = False
            notice = "Предложение отклонено."

        #передаем решение во внутреннюю логику
        #получаем айди чела который предложил цель
        other = goals.respond(
            store, uid, number, accept=accepted
        )

        #показываем обновленный экран цели
        await show_goal(store, message, uid, other, notice)

    #если команда неизвестная
    else:
        raise ValueError("Кнопка устарела. Открой раздел «Друзья».")
