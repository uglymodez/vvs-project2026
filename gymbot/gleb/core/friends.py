# РЕАЛИЗУЕТ СИСТЕМУ ДРУЗЕЙ, ГЕНЕРИРУЕТ ПРИГЛОСЫ, ДОБАВЛЯЕТ И УДАЛЯЕТ ДРУЗЕЙ, ПОЛУЧАЕТ ИНФОРМАЦИЮ О ТРЕНИРОВКАХ И ПРОГРЕССЕ
import secrets  #генерим случайные коды приглашений

#берем функцию которая находит начало недели
from .store import monday


#создаем приглашение для друга
#owner это айди чела который создает приглашение
def new_invite(store, owner):
    #генерим случайный код из 18 байтов
    token = secrets.token_urlsafe(18)

    #with сохраняет изменения в бд если все гуд
    with store.db:
        #INSERT OR REPLACE добавляет запись или заменяет старую
        #owner это владелец приглашения, token это сам код
        #вместо вопросиков подставляются значения из кортежа
        store.db.execute(
            "INSERT OR REPLACE INTO friend_invites(owner, token) VALUES(?, ?)",
            (owner, token)
        )

    #возвращаем код для создания ссылки
    return token


#чекаем приглашение и находим кто его создал
#uid это айди чела который хочет принять приглашение
def inviter(store, uid, token):
    #store.one достает одну запись из бд
    #i это сокращенное название таблицы friend_invites
    #u это сокращенное название таблицы users
    #JOIN соединяет две таблицы по айди владельца
    #достаем айди и имя того кто создал приглашение
    owner = store.one(
        """SELECT u.id, u.name FROM friend_invites i
           JOIN users u ON u.id=i.owner WHERE i.token=?""",
        (token,)
    )

    #если такого приглашения нет store.one вернет None
    if owner is None:
        #передаем ошибку дальше
        raise ValueError("Ссылка уже использована или заменена. Попроси новое приглашение.")

    #owner это словарь с данными владельца приглашения
    #чекаем чтобы чел не добавил сам себя
    if owner["id"] == uid:
        raise ValueError("Это твоё приглашение. Отправь ссылку другу.")

    #sorted сортирует айди двух челов по возрастанию
    #ставим меньший айди первым чтобы не было дублей
    pair = sorted((uid, owner["id"]))

    #чекаем есть ли такая пара в таблице друзей
    #SELECT 1 нужен просто чтобы узнать есть запись или нет
    friend = store.one(
        "SELECT 1 FROM friends WHERE first_id=? AND second_id=?",
        pair
    )

    #если запись есть значит они уже друзья
    if friend:
        raise ValueError("Вы уже друзья.")

    #возвращаем данные владельца приглашения
    return owner


#принимаем приглашение
def accept(store, uid, token):
    #используем транзакцию чтобы выполнить все действия вместе
    #если что-то пойдет не так отменяем все изменения
    with store.transaction():
        #вызываем функцию выше чтобы проверить приглашение
        #если все гуд получаем данные владельца
        owner = inviter(store, uid, token)

        #сортируем айди двух челов
        pair = sorted((uid, owner["id"]))

        #INSERT INTO добавляет новую запись в таблицу
        #записываем два айди в таблицу друзей
        #одной записи достаточно чтобы дружба была взаимной
        store.db.execute(
            "INSERT INTO friends VALUES(?, ?)",
            pair
        )

        #DELETE FROM удаляет запись из таблицы
        #удаляем приглашение по его коду
        #чтобы одну ссылку нельзя было использовать два раза
        store.db.execute(
            "DELETE FROM friend_invites WHERE token=?",
            (token,)
        )

    #возвращаем данные нового друга
    return owner


#удаляем чела из друзей
#uid это наш айди, other_id это айди друга
def remove(store, uid, other_id):
    #сортируем айди чтобы найти правильную пару в бд
    pair = sorted((uid, other_id))

    #сохраняем изменения если все прошло нормально
    with store.db:
        #удаляем запись где совпадают оба айди
        #дружба удаляется сразу у обоих челов
        store.db.execute(
            "DELETE FROM friends WHERE first_id=? AND second_id=?",
            pair
        )


#достаем список друзей чела
def friend_list(store, uid):
    #store.all достает все записи которые подходят под запрос
    #SELECT id, name достает айди и имена друзей
    #IN проверяет находится ли айди в полученном списке
    #ищем чела и в первом и во втором столбце таблицы друзей
    #UNION ALL соединяет результаты двух запросов
    #ORDER BY сортирует друзей по имени, потом по айди
    friends = store.all(
        """SELECT id, name FROM users WHERE id IN (
            SELECT second_id FROM friends WHERE first_id=?
            UNION ALL
            SELECT first_id FROM friends WHERE second_id=?
        ) ORDER BY name, id""",
        #два раза передаем айди потому что два вопросика
        (uid, uid)
    )

    #возвращаем список словарей с данными друзей
    return friends


#чекаем являются ли челы друзьями
#viewer это тот кто хочет посмотреть чужую статистику
#other_id это тот чью статистику хотят посмотреть
def require_friends(store, viewer, other_id):
    #ставим меньший айди первым
    pair = sorted((viewer, other_id))

    #ищем такую пару в таблице друзей
    friend = store.one(
        "SELECT 1 FROM friends WHERE first_id=? AND second_id=?",
        pair
    )

    #если запись не нашли значит они не друзья
    #не даем смотреть чужую статистику
    if not friend:
        raise ValueError("Доступно только подтверждённым друзьям.")

    #возвращаем отсортированные айди друзей
    return pair


#считаем колво дней когда чел ходил в зал за неделю
#week это дата начала нужной недели
def gym_days(store, uid, week):
    #COUNT считает колво записей
    #DISTINCT убирает повторяющиеся даты
    #если чел тренировался два раза за день считаем один день
    #AS days дает название полученному числу
    #IS NOT NULL проверяет что время окончания трени записано
    #week_start проверяет что треня была на нужной неделе
    #location='gym' учитывает только трени в зале
    result = store.one(
        """SELECT COUNT(DISTINCT local_day) AS days FROM workouts
           WHERE user_id=?
           AND finished_at IS NOT NULL
           AND week_start=?
           AND location='gym'""",
        (uid, week)
    )

    #достаем из словаря колво дней
    return result["days"]


#смотрим прогресс друга
def progress(store, viewer, other_id):
    #сначала чекаем что они друзья
    #если нет функция выше выдаст ошибку
    require_friends(store, viewer, other_id)

    #получаем текущее время по часовому поясу друга
    local = store.local_now(other_id)

    #date оставляет только дату без времени
    day = local.date()

    #monday находит дату понедельника этой недели
    #isoformat переводит дату в строку типа 2026-12-07
    week = monday(day).isoformat()

    #достаем айди трени, дату и место проведения
    #берем только законченные трени
    #DESC сортирует от новых к старым
    #LIMIT 5 ограничивает колво записей до пяти
    recent = store.all(
        """SELECT id, local_day, location FROM workouts
           WHERE user_id=? AND finished_at IS NOT NULL
           ORDER BY finished_at DESC, id DESC LIMIT 5""",
        (other_id,)
    )

    #recent это список словарей с тренями друга
    #перебираем каждую треню из этого списка
    for workout in recent:
        #pop достает значение по ключу и удаляет этот ключ
        #айди нужен для поиска упражнений но показывать его не надо
        workout_id = workout.pop("id")

        #достаем упражнения из таблицы подходов по айди трени
        #GROUP BY объединяет одинаковые упражнения
        #чтобы упражнение не повторялось из-за нескольких подходов
        #MIN(id) находит айди первого подхода каждого упражнения
        #ORDER BY сортирует упражнения по айди первого подхода
        rows = store.all(
            """SELECT exercise FROM sets WHERE workout_id=?
               GROUP BY exercise ORDER BY MIN(id)""",
            (workout_id,)
        )

        #создаем пустой список для упражнений
        exercises = []

        #перебираем все найденные упражнения
        for row in rows:
            #append добавляет название упражнения в список
            exercises.append(row["exercise"])

        #создаем новый ключ exercises в словаре трени
        #записываем туда список упражнений
        workout["exercises"] = exercises

    #вызываем функцию которая считает дни посещения зала
    days = gym_days(store, other_id, week)

    #возвращаем два значения
    #колво дней в зале и список последних тренек
    return days, recent
