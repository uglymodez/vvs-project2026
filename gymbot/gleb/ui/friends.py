#ОТОБРАЖАЕТ СПИСОК ДРУЗЕЙ, СОЗДАЁТ ССЫЛКИ-ПРИГЛАШЕНИЯ, ПОКАЗЫВАЕТ ДНЕВНИКИ ДРУЗЕЙ И ОБРАБАТЫВАЕТ НАЖАТИЯ КНОПОК
from datetime import date  #для работы с датами
from html import escape  #чтобы текст не ломал разметку сообщения
from urllib.parse import quote, urlencode  #для создания ссылок

#берем кнопки и клавиатуру из библиотеки телеграм бота
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

#берем внутреннюю логику друзей которую уже разобрали
from gymbot.gleb.core import friends

#берем готовые функции для создания интерфейса
from gymbot.maxim.ui.common import home_button, keyboard, screen


#показываем список друзей
#page это номер страницы, начинаем с нулевой
async def show_friends(store, message, uid, page=0):

    #достаем список друзей из бд
    people = friends.friend_list(store, uid)

    #считаем колво друзей
    count = len(people)

    #на одной странице максимум 10 друзей
    #// это деление без остатка
    last = max(0, (count - 1) // 10)

    #не даем выйти за последнюю страницу
    page = min(page, last)

    #определяем каких друзей показываем на странице
    start = page * 10
    end = start + 10

    #список рядов кнопок
    rows = []

    #берем нужные 10 челов из списка
    for person in people[start:end]:

        name = person["name"]
        person_id = person["id"]

        #создаем команду которая сработает при нажатии
        action = f"friend:view:{person_id}"

        #добавляем отдельную кнопку для каждого друга
        rows.append([(name, action)])

    #кнопки переключения страниц
    pages = []

    #если мы не на первой странице добавляем назад
    if page > 0:
        pages.append(("← Назад", f"friend:list:{page - 1}"))

    #если есть следующая страница добавляем дальше
    if page < last:
        pages.append(("Дальше →", f"friend:list:{page + 1}"))

    #если кнопки переключения есть добавляем их
    if pages:
        rows.append(pages)

    #добавляем кнопку приглашения друга
    rows.append([("Пригласить друга", "friend:new")])

    #добавляем кнопку возврата в главное меню
    rows.append(home_button())

    #текст зависит от наличия друзей
    if people:
        hint = "Выбери имя, чтобы открыть дневник."
    else:
        hint = "Пока друзей нет. Отправь первое приглашение."

    #создаем заголовок сообщения
    title = f"👥 Друзья · {count}"

    #отправляем сообщение вместе с кнопками
    #await ждет завершения отправки
    await message.answer(
        screen(title, hint),
        reply_markup=keyboard(rows)
    )


#показываем полученное приглашение в друзья
async def show_invite(store, message, uid, token):

    #пытаемся найти владельца приглашения
    try:
        owner = friends.inviter(store, uid, token)

    #если приглашение неправильное ловим ошибку
    except ValueError as exc:

        #переводим ошибку в текст
        error = escape(str(exc))

        #показываем сообщение об ошибке
        await message.answer(
            screen("💬 Приглашение", error)
        )

        #останавливаем выполнение функции
        return

    #достаем имя чела который пригласил
    name = escape(owner["name"])

    #<b> делает текст жирным в сообщении
    #\n переносит текст на новую строку
    text = (
        "<b>🤝 Приглашение в друзья</b>\n\n"
        f"<b>{name}</b> предлагает добавить друг друга в друзья.\n\n"
        "После принятия вы оба увидите число дней в зале за неделю, даты и упражнения пяти последних "
        "завершённых тренировок. Вес, заметки и самочувствие остаются личными."
    )

    #создаем две кнопки в одном ряду
    rows = [
        [
            ("Принять", "friend:accept:" + token),
            ("Пропустить", "friend:list:0")
        ]
    ]

    await message.answer(
        text,
        reply_markup=keyboard(rows)
    )


#обрабатываем нажатия кнопок в разделе друзей
#action это команда которая пришла от кнопки
async def friends_action(store, content, message, uid, action):

    #разбиваем команду по двоеточиям
    #например friend:view:123 станет списком из 3 элементов
    parts = action.split(":")

    #достаем тип действия
    kind = parts[1]

    #если чел закончил отправлять приглашение
    if action == "friend:done":

        #возвращаем его к списку друзей
        await show_friends(store, message, uid)
        return

    #чекаем правильность полученной команды
    #у большинства команд должно быть 3 части
    if kind != "new" and len(parts) != 3:
        raise ValueError("Кнопка устарела. Вернись в меню.")

    #если чел хочет пригласить друга
    if kind == "new":

        #получаем информацию о нашем боте
        me = await message.bot.get_me()

        #генерим код приглашения через core/friends.py
        token = friends.new_invite(store, uid)

        #создаем ссылку для входа в бота с приглашением
        link = f"https://t.me/{me.username}?start=f_{token}"

        #достаем имя чела который создает приглашение
        name = store.user(uid)["name"]

        #текст который получит его друг
        invitation = (
            f"{name} приглашает тебя в друзья в GymBro Bot 🏋️\n"
            "Открой ссылку и прими приглашение, чтобы видеть посещения зала "
            "и последние тренировки друг друга."
        )

        #собираем данные для отправки ссылки
        data = {
            "url": link,
            "text": invitation
        }

        #urlencode переводит данные в формат ссылки
        #чтобы пробелы и другие символы не ломали ссылку
        share_url = "https://t.me/share/url?" + urlencode(
            data,
            quote_via=quote
        )

        #создаем кнопку для отправки приглашения
        #url открывает ссылку при нажатии
        buttons = [
            [
                InlineKeyboardButton(
                    text="Отправить другу",
                    url=share_url
                )
            ],
            [
                InlineKeyboardButton(
                    text="Готово",
                    callback_data="friend:done"
                )
            ]
        ]

        #callback_data это команда которую получит бот
        #InlineKeyboardMarkup собирает кнопки в клавиатуру
        markup = InlineKeyboardMarkup(
            inline_keyboard=buttons
        )

        #отправляем сообщение с готовыми кнопками
        await message.answer(
            screen(
                "✉️ Пригласи друга",
                "Нажми «Отправить другу», выбери чат и отправь приглашение.",
                "<i>Ссылку может принять один человек.</i>\nПосле отправки нажми «Готово»."
            ),
            reply_markup=markup
        )

        return

    #если чел принял приглашение
    if kind == "accept":

        #достаем код приглашения из команды
        token = parts[2]

        #добавляем челов в друзья через core
        friends.accept(store, uid, token)

        await message.answer("🤝 Теперь вы друзья.")
        return

    #достаем число из третьей части команды
    #это может быть номер страницы или айди друга
    number = int(parts[2])

    #чекаем допустимые пределы числа
    #** это возведение в степень
    if not 0 <= number < 2**63:
        raise ValueError("Кнопка устарела. Вернись в меню.")

    #если чел хочет открыть список друзей
    if kind == "list":
        await show_friends(store, message, uid, number)

    #если чел хочет удалить друга
    elif kind == "remove":

        #удаляем друга через внутреннюю логику
        friends.remove(store, uid, number)

        #снова показываем список друзей
        await show_friends(store, message, uid)

    #если чел хочет посмотреть дневник друга
    elif kind == "view":

        #получаем колво дней в зале и последние трени
        days, workouts = friends.progress(store, uid, number)

        #достаем имя друга из бд
        person = store.one(
            "SELECT name FROM users WHERE id=?",
            (number,)
        )

        name = escape(person["name"])

        #создаем список строк будущего сообщения
        lines = [
            f"<b>📒 Дневник · {name}</b>\n",
            f"🏋️ Дней в зале с понедельника: <b>{days}</b>",
            "\n<b>Последние тренировки</b>"
        ]

        #переводим названия мест на русский
        places = {
            "gym": "зал",
            "home": "дома",
            None: "место не указано"
        }

        #запоминаем есть ли треня без указанного места
        unknown_place = False

        #перебираем последние трени друга
        for workout in workouts:

            #переводим текст из бд обратно в дату
            day = date.fromisoformat(workout["local_day"])

            #делаем привычный формат даты день месяц год
            day = day.strftime("%d.%m.%Y")

            #достаем место проведения трени
            location = workout["location"]

            #если места нет запоминаем это
            if location is None:
                unknown_place = True

            #get достает значение из словаря
            #если ключа нет вернет второй аргумент
            place = places.get(location, "место не указано")

            #сюда складываем названия упражнений
            names = []

            #перебираем айди упражнений из трени
            for key in workout["exercises"]:

                #ищем упражнение в каталоге
                exercise = content.exercises.get(key, {})

                #достаем название упражнения
                exercise_name = exercise.get(
                    "name",
                    "Упражнение из архива"
                )

                #защищаем разметку сообщения
                exercise_name = escape(exercise_name)

                names.append(exercise_name)

            #сюда складываем строки с упражнениями
            exercise_lines = []

            for exercise_name in names:
                exercise_lines.append("• " + exercise_name)

            #join соединяет строки через перенос строки
            exercise_text = "\n".join(exercise_lines)

            #собираем информацию об одной трене
            workout_text = (
                f"\n<b>{day}</b> · {place}\n"
                + exercise_text
            )

            #добавляем треню в общее сообщение
            lines.append(workout_text)

        #если законченных тренек нет
        if not workouts:
            lines.append("Завершённых тренировок пока нет.")

        #если были трени без указанного места
        if unknown_place:
            lines.append(
                "Занятия без указанного места не входят в счётчик зала."
            )

        #создаем кнопки для действий с другом
        rows = [
            [("Совместная цель", f"goal:open:{number}")],
            [("Удалить из друзей", f"friend:remove:{number}")],
            [("← Друзья", "friend:list:0")]
        ]

        #объединяем все строки в одно сообщение
        text = "\n".join(lines)

        #отправляем дневник друга
        await message.answer(
            text,
            reply_markup=keyboard(rows)
        )

    #если получили неизвестную команду
    else:
        raise ValueError("Кнопка устарела. Открой /menu.")
