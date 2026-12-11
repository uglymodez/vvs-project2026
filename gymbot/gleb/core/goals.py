#СОЗДАЁТ СОВМЕСТНЫЕ ЦЕЛИ ДРУЗЕЙ, ОБРАБАТЫВАЕТ ИХ ПРИНЯТИЕ И ОТКЛОНЕНИЕ, ОПРЕДЕЛЯЕТ СРОК ДЕЙСТВИЯ ЦЕЛЕЙ
#библиотеки для работы с датой и временем
from datetime import datetime, time, timedelta, timezone

#берем проверку дружбы из предыдущего файла
from .friends import require_friends

#функции для нахождения начала недели и текущего времени
from .store import monday, utcnow


#чекаем есть ли у друзей общая цель
#uid это наш айди, other это айди друга
def current(store, uid, other):
    #чекаем дружбу и получаем отсортированные айди
    pair = require_friends(store, uid, other)

    #достаем айди двух челов из списка
    first = pair[0]
    second = pair[1]

    #текущее время для проверки срока действия цели
    now = utcnow()

    #ищем общую цель этих двух челов
    #expires_at это время когда цель перестанет действовать
    #берем только цели срок которых еще не закончился
    goal = store.one(
        """SELECT * FROM shared_goals
           WHERE first_id=? AND second_id=? AND expires_at>?""",
        (first, second, now)
    )

    #возвращаем цель или None если ее нет
    return goal


#предлагаем другу общую цель
#target это колво посещений зала
def propose(store, uid, other, target):
    #можно выбрать от одной до трех тренек
    if target not in (1, 2, 3):
        raise ValueError("Выбери от одного до трёх посещений.")

    #если что-то пойдет не так отменяем изменения в бд
    with store.transaction():

        #чекаем есть ли у этой пары уже цель
        existing = current(store, uid, other)

        #если цель есть вторую создавать нельзя
        if existing:
            raise ValueError("У вашей пары уже есть цель на эту неделю. Открой её в дневнике друга.")

        #сортируем айди двух челов
        pair = sorted((uid, other))

        first = pair[0]
        second = pair[1]

        #получаем местное время чела
        local = store.local_now(uid)

        #получаем только дату без времени
        day = local.date()

        #находим понедельник этой недели
        week = monday(day)

        #прибавляем 7 дней получаем следующий понедельник
        next_week = week + timedelta(days=7)

        #combine соединяет дату и время
        #time.min это самое начало дня 00:00
        #tzinfo это часовой пояс чела
        end = datetime.combine(
            next_week,
            time.min,
            tzinfo=local.tzinfo
        )

        #переводим время окончания цели в UTC
        end_utc = end.astimezone(timezone.utc)

        #переводим даты в строки для хранения в бд
        week_text = week.isoformat()
        end_text = end_utc.isoformat()

        #удаляем старую цель если срок ее уже закончился
        #чтобы старая запись не мешала создать новую
        store.db.execute(
            """DELETE FROM shared_goals
               WHERE first_id=? AND second_id=?""",
            (first, second)
        )

        #создаем новую запись в таблице общих целей
        #sender это айди чела который предложил цель
        #week_start начало недели
        #expires_at время окончания цели
        #target сколько дней нужно сходить в зал
        cursor = store.db.execute(
            """INSERT INTO shared_goals
               (first_id, second_id, sender,
                week_start, expires_at, target)
               VALUES(?,?,?,?,?,?)""",
            (first, second, uid, week_text, end_text, target)
        )

        #lastrowid это айди только что созданной записи
        goal_id = cursor.lastrowid

        #достаем данные новой цели по ее айди
        goal = store.one(
            "SELECT * FROM shared_goals WHERE id=?",
            (goal_id,)
        )

        return goal


#принимаем или отклоняем предложение друга
#goal_id это айди цели
#accept это True если приняли и False если отклонили
def respond(store, uid, goal_id, accept):

    with store.transaction():

        #текущее время для проверки срока цели
        now = utcnow()

        #ищем цель по ее айди
        #IN чекает входит ли чел в эту пару друзей
        #sender!=? не дает челу принять свое предложение
        #accepted=0 значит цель еще не приняли
        #expires_at>? значит срок цели еще не закончился
        goal = store.one(
            """SELECT * FROM shared_goals
               WHERE id=?
               AND ? IN (first_id, second_id)
               AND sender!=?
               AND accepted=0
               AND expires_at>?""",
            (goal_id, uid, uid, now)
        )

        #если подходящая цель не найдена выдаем ошибку
        if not goal:
            raise ValueError("Предложение уже закрыто или адресовано другому человеку.")

        #если чел принял цель
        if accept:

            #меняем значение accepted с 0 на 1
            store.db.execute(
                "UPDATE shared_goals SET accepted=1 WHERE id=?",
                (goal_id,)
            )

        #если чел отклонил цель
        else:

            #удаляем ее из бд
            store.db.execute(
                "DELETE FROM shared_goals WHERE id=?",
                (goal_id,)
            )

        #возвращаем айди чела который предложил цель
        return goal["sender"]


#достаем все активные общие цели чела
def active_for(store, uid):

    now = utcnow()

    #ищем цели в которых участвует чел
    #берем только принятые цели
    #чекаем что срок их действия еще не закончился
    #ORDER BY id сортирует цели по айди
    goals = store.all(
        """SELECT * FROM shared_goals
           WHERE ? IN (first_id, second_id)
           AND accepted=1
           AND expires_at>?
           ORDER BY id""",
        (uid, now)
    )

    #возвращаем список активных целей
    return goals
