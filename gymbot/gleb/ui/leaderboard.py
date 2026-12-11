#ОТОБРАЖАЕТ РЕЙТИНГ СПОРТСМЕНОВ, ОБРАБАТЫВАЕТ ВВОД НИКНЕЙМОВ И СИЛОВЫХ РЕЗУЛЬТАТОВ
import re  #для поиска нужных частей текста
import secrets  #генерим случайные коды подтверждения
from html import escape  #защищаем разметку сообщений

#берем внутреннюю логику рейтинга
from gymbot.gleb.core import leaderboard

#берем состояния чела и готовые функции интерфейса
from gymbot.maxim.ui.common import Flow, home_button, keyboard, screen


#обрабатываем вес который чел ввел в сообщении
def parse_single(text, exercise):

    #убираем пробелы по краям
    text = text.strip()

    #переводим все буквы в нижний регистр
    text = text.lower()

    #заменяем запятую на точку чтобы получить дробное число
    text = text.replace(",", ".")

    #если упражнение это жим лежа
    if exercise == "bench":

        #убираем лишние слова перед числом
        #например мой жим лежа 100 кг станет 100 кг
        text = re.sub(
            r"^(?:(?:мой )?жим(?: л[её]жа)?(?: на раз)?|жму)\s*[:—-]?\s+",
            "",
            text
        )

    #шаблон допустимого ввода веса
    #разрешаем целое или дробное число
    #после числа можно написать кг или kg
    #также можно указать что это вес на один повтор
    pattern = r"([0-9]{1,4}(?:\.[0-9]{1,2})?)\s*(?:кг|kg)?(?:\s*(?:[xх×]\s*1|на раз))?"

    #fullmatch чекает подходит ли весь текст под шаблон
    match = re.fullmatch(pattern, text)

    #если текст не подходит под шаблон выдаем ошибку
    if not match:
        raise ValueError(
            "Введи вес одного повтора в кг, например 140 или 82,5 кг (от 0,01 до 1000)."
        )

    #достаем найденное число и переводим в вещественное
    weight = float(match[1])

    #чекаем допустимые пределы веса
    if weight <= 0 or weight > 1000:
        raise ValueError(
            "Введи вес одного повтора в кг, например 140 или 82,5 кг (от 0,01 до 1000)."
        )

    return weight


#показываем рейтинг
#key это айди упражнения
#если key пустой показываем главное меню рейтинга
async def show_board(store, content, message, uid, key=""):

    #чекаем участвует ли чел в рейтинге
    participant = leaderboard.member(store, uid)

    #сюда складываем ряды кнопок
    rows = []

    #если чел выбрал конкретное упражнение
    if key:

        #достаем упражнение из каталога
        exercise = content.exercises[key]

        name = escape(exercise["name"])

        #создаем строки будущего сообщения
        lines = [
            f"<b>🏆 {name} · топ-5</b>\n",
            exercise["weight_hint"],
            ""
        ]

        #получаем пятерку лучших челов из core
        results = leaderboard.top_five(store, key)

        #место первого участника
        place = 1

        #перебираем результаты участников
        for result in results:

            #если результат чел указал вручную
            if result["manual"]:
                source = "на 1 раз, указан вручную"

            #если чел сделал один повтор на трене
            elif result["reps"] == 1:
                source = "1 повтор из дневника"

            #если результат рассчитан по нескольким повторам
            else:
                weight = result["weight"]
                reps = result["reps"]

                #:g выводит число без лишних нулей
                source = f"расчёт по {weight:g} кг × {reps}"

            #первые три места получают медаль
            if place == 1:
                medal = "🥇"
            elif place == 2:
                medal = "🥈"
            elif place == 3:
                medal = "🥉"
            else:
                medal = f"{place}."

            #достаем ник и результат чела
            nickname = escape(result["nickname"])
            score = result["score"]

            #собираем строку с результатом участника
            line = (
                f"{medal} {nickname} — <b>{score:g} кг</b>\n"
                f"<i>{source}</i>\n"
            )

            lines.append(line)

            #переходим к следующему месту
            place += 1

        #если в рейтинге еще никого нет
        if not results:
            lines.append("Пока никто не добавил результат.")

        #если чел участвует в рейтинге
        if participant:

            #достаем его результат введенный вручную
            own = leaderboard.single(store, uid, key)

            #если результат уже есть показываем его
            if own:
                weight = own["weight"]

                lines.append(
                    f"Твой максимум, указанный вручную: {weight:g} кг."
                )

            #кнопка для ввода нового максимума
            rows.append(
                [("Указать максимум", f"board:enter:{key}")]
            )

        #если чел еще не участвует
        else:
            rows.append(
                [("Участвовать", f"board:join:{key}")]
            )

        #кнопка возврата к выбору упражнений
        rows.append(
            [("← Выбрать другое упражнение", "board:menu")]
        )

    #если конкретное упражнение не выбрано
    else:

        #показываем главное меню рейтинга
        lines = [
            "<b>🏆 Лидерборд</b>\n",
            "Выбери упражнение, чтобы увидеть пять лучших результатов."
        ]

        #items дает ключ и значение из словаря
        #key это айди упражнения
        #exercise это словарь с данными упражнения
        for key, exercise in content.exercises.items():

            #берем только упражнения с весом
            if exercise["uses_weight"]:

                name = exercise["name"]

                #создаем команду для открытия рейтинга упражнения
                action = f"board:view:{key}"

                rows.append([(name, action)])

        #если чел уже участвует в рейтинге
        if participant:

            #показываем его ник
            nickname = escape(participant["nickname"])
            lines.append(f"\nТвой ник: <b>{nickname}</b>")

            #добавляем кнопку выхода
            rows.append(
                [("Выйти из рейтинга", "board:leave")]
            )

        #если чел еще не участвует
        else:
            rows.append(
                [("Участвовать", "board:join")]
            )

    #добавляем кнопку главного меню
    rows.append(home_button())

    #соединяем все строки сообщения
    text = "\n".join(lines)

    #отправляем сообщение и клавиатуру
    await message.answer(
        text,
        reply_markup=keyboard(rows)
    )


#обрабатываем нажатия кнопок рейтинга
#state хранит информацию о текущем действии чела
async def board_action(store, content, message, uid, state, action):

    #разбиваем команду по двоеточиям
    parts = action.split(":")

    #достаем тип действия
    kind = parts[1]

    #если в команде есть третья часть достаем ее
    if len(parts) == 3:
        key = parts[2]
    else:
        key = ""

    #если чел подтверждает сохранение веса или выход
    if kind in ("save", "exit"):

        #достаем временно сохраненные данные
        data = await state.get_data()

        #достаем текущее состояние чела
        current = await state.get_state()

        #чекаем что чел находится на этапе подтверждения
        if current != Flow.leaderboard_confirm.state:
            raise ValueError(
                "Эта кнопка устарела. Открой лидерборд заново."
            )

        #чекаем совпадает ли команда с сохраненным подтверждением
        #это не дает использовать старые кнопки
        if action != data.get("confirmation"):
            raise ValueError(
                "Эта кнопка устарела. Открой лидерборд заново."
            )

        #если чел подтвердил выход из рейтинга
        if kind == "exit":

            leaderboard.leave(store, uid)

        #если чел подтвердил сохранение веса
        else:

            exercise = data["exercise"]
            weight = data["weight"]

            #сохраняем результат через core
            leaderboard.save_single(
                store, uid, exercise, weight
            )

        #очищаем временные данные и состояние
        await state.clear()

        #если упражнения нет получим пустую строку
        key = data.get("exercise", "")

        #показываем обновленный рейтинг
        await show_board(store, content, message, uid, key)

        return

    #если в команде указано упражнение
    if key:

        #ищем упражнение в каталоге
        exercise = content.exercises.get(key, {})

        #чекаем что упражнение существует и используется вес
        if not exercise.get("uses_weight"):
            raise ValueError("Выбери упражнение из лидерборда.")

    #создаем кнопку назад
    if key:
        back = ("← Назад", f"board:view:{key}")
    else:
        back = ("← Назад", "board:menu")

    #если чел открывает меню или рейтинг упражнения
    if kind == "menu" or (kind == "view" and key):

        await state.clear()

        await show_board(
            store, content, message, uid, key
        )

    #если чел хочет участвовать в рейтинге
    elif kind == "join":

        #сохраняем выбранное упражнение
        await state.set_data({"exercise": key})

        #переводим чела в состояние ожидания ника
        await state.set_state(Flow.leaderboard_nick)

        #просим чела ввести ник
        await message.answer(
            screen(
                "✏️ Твой ник в рейтинге",
                "Введи ник для рейтинга.",
                "Под ним все пользователи бота увидят твои лучшие результаты из завершённых тренировок и максимумы, которые ты укажешь вручную.",
                "<i>Выйти можно в меню лидерборда.</i>"
            ),
            reply_markup=keyboard([[back]])
        )

    #если чел хочет указать максимальный вес
    elif kind == "enter" and key:

        #чекаем что чел участвует в рейтинге
        if not leaderboard.member(store, uid):
            raise ValueError(
                "Сначала выбери «Участвовать» и задай ник."
            )

        #сохраняем выбранное упражнение
        await state.set_data({"exercise": key})

        #переводим чела в состояние ожидания веса
        await state.set_state(Flow.leaderboard_weight)

        #достаем данные упражнения
        exercise = content.exercises[key]

        name = escape(exercise["name"])
        hint = exercise["weight_hint"]

        #просим чела ввести вес
        await message.answer(
            screen(
                "💪 Максимум на один повтор",
                f"<b>{name}</b>\n{hint}",
                "Напиши известный вес, например <code>140 кг</code>.\n"
                "Можно заменить ранее указанный максимум."
            ),
            reply_markup=keyboard([[back]])
        )

    #если чел хочет выйти из рейтинга
    elif kind == "leave":

        #генерим случайный код подтверждения выхода
        #token_hex из 6 случайных байтов делает 12 символов
        token = secrets.token_hex(6)

        #создаем уникальную команду для кнопки
        confirmation = "board:exit:" + token

        #сохраняем команду во временные данные
        await state.set_data(
            {"confirmation": confirmation}
        )

        #ждем подтверждения действия
        await state.set_state(Flow.leaderboard_confirm)

        #создаем кнопки подтверждения и возврата
        rows = [
            [("Выйти", confirmation)],
            [back]
        ]

        await message.answer(
            screen(
                "🚪 Выйти из лидерборда?",
                "Бот скроет результаты и удалит максимумы, введённые вручную.",
                "Тренировки останутся в дневнике."
            ),
            reply_markup=keyboard(rows)
        )

    #если команда неизвестная
    else:
        raise ValueError(
            "Кнопка устарела. Открой лидерборд заново."
        )


#обрабатываем текст который чел ввел в разделе рейтинга
#current это текущее состояние чела
#data это сохраненные временные данные
async def board_input(store, content, message, uid, state, current, data):

    #достаем выбранное ранее упражнение
    key = data["exercise"]

    #достаем текст сообщения
    text = message.text

    #если текста нет используем пустую строку
    if not text:
        text = ""

    #если бот ждал ввод ника
    if current == Flow.leaderboard_nick.state:

        #добавляем чела в рейтинг
        leaderboard.join(store, uid, text)

        #очищаем временные данные
        await state.clear()

        #показываем рейтинг
        await show_board(
            store, content, message, uid, key
        )

        return

    #обрабатываем введенный челом вес
    weight = parse_single(text, key)

    #создаем случайный код для подтверждения сохранения
    token = secrets.token_hex(6)

    confirmation = "board:save:" + token

    #добавляем вес и код подтверждения во временные данные
    #update_data не удаляет уже сохраненное упражнение
    await state.update_data(
        weight=weight,
        confirmation=confirmation
    )

    #переводим чела в состояние подтверждения
    await state.set_state(Flow.leaderboard_confirm)

    #достаем название упражнения
    exercise = content.exercises[key]
    name = escape(exercise["name"])

    #создаем кнопки подтверждения и возврата
    rows = [
        [("Подтвердить", confirmation)],
        [("← Назад", f"board:view:{key}")]
    ]

    #показываем введенный результат перед сохранением
    await message.answer(
        screen(
            "📝 Проверь максимум",
            name,
            f"<b>{weight:g} кг × 1</b>",
            "Указать этот максимум в рейтинге?\n"
            "<i>В дневник тренировка не добавится.</i>"
        ),
        reply_markup=keyboard(rows)
    )
