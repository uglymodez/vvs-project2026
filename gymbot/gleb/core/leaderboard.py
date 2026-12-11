#РЕГИСТРИРУЕТ УЧАСТНИКОВ РЕЙТИНГА, ПРОВЕРЯЕТ УНИКАЛЬНОСТЬ НИКНЕЙМОВ, СОХРАНЯЕТ СИЛОВЫЕ РЕЗУЛЬТАТЫ И ФОРМИРУЕТ ТОП-5 СПОРТСМЕНОВ ПО КАЖДОМУ УПРАЖНЕНИЮ
#берем функцию расчета максимального веса на раз
from .strength import estimate_1rm


#чекаем участвует ли чел в рейтинге
def member(store, uid):

    #ищем ник чела по его айди
    result = store.one(
        "SELECT nickname FROM leaderboard_members WHERE user_id=?",
        (uid,)
    )

    #если чел не участвует вернется None
    return result


#добавляем чела в рейтинг или меняем его ник
def join(store, uid, nickname):

    #strip убирает лишние пробелы по краям ника
    nickname = nickname.strip()

    #len считает колво символов в нике
    length = len(nickname)

    #чекаем допустимую длину ника
    if length < 1 or length > 24:
        raise ValueError("Ник — от 1 до 24 символов. Подойдут буквы, цифры, дефис и подчёркивание.")

    #перебираем каждый символ ника
    for symbol in nickname:

        #isalnum чекает является ли символ буквой или цифрой
        #также разрешаем дефис и нижнее подчеркивание
        if not symbol.isalnum() and symbol not in "_-":
            raise ValueError("Ник — от 1 до 24 символов. Подойдут буквы, цифры, дефис и подчёркивание.")

    #casefold приводит ник к единому регистру
    #чтобы Gleb и gleb считались одинаковыми никами
    key = nickname.casefold()

    #все действия выполняем в одной транзакции
    with store.transaction():

        #чекаем не занят ли ник другим челом
        #user_id!=? исключает самого владельца ника
        result = store.one(
            """SELECT 1 FROM leaderboard_members
               WHERE nickname_key=? AND user_id!=?""",
            (key, uid)
        )

        #если такой ник уже занят выдаем ошибку
        if result:
            raise ValueError("Этот ник уже занят. Напиши другой.")

        #добавляем чела в таблицу участников рейтинга
        #ON CONFLICT срабатывает если такой айди уже есть
        #в таком случае просто обновляем ник
        #excluded содержит новые значения которые хотели записать
        store.db.execute(
            """INSERT INTO leaderboard_members
               (user_id, nickname, nickname_key)
               VALUES(?,?,?)
               ON CONFLICT(user_id) DO UPDATE SET
               nickname=excluded.nickname,
               nickname_key=excluded.nickname_key""",
            (uid, nickname, key)
        )


#чел выходит из рейтинга
def leave(store, uid):

    with store.db:

        #удаляем запись участника по его айди
        #его обычные трени при этом не удаляются
        store.db.execute(
            "DELETE FROM leaderboard_members WHERE user_id=?",
            (uid,)
        )


#достаем вес который чел указал на один повтор
#exercise это айди упражнения
def single(store, uid, exercise):

    #ищем результат по айди чела и упражнения
    result = store.one(
        """SELECT weight FROM leaderboard_singles
           WHERE user_id=? AND exercise=?""",
        (uid, exercise)
    )

    return result


#сохраняем результат чела на один повтор
def save_single(store, uid, exercise, weight):

    #используем уже знакомую функцию расчета веса на раз
    #передаем один повтор поэтому результат равен самому весу
    #функция также чекает допустимость переданных значений
    weight = estimate_1rm(weight, 1)

    with store.transaction():

        #чекаем участвует ли чел в рейтинге
        result = member(store, uid)

        #если не участвует то записывать результат нельзя
        if not result:
            raise ValueError("Сначала выбери «Участвовать» и задай ник.")

        #записываем результат по конкретному упражнению
        #если результат уже есть то обновляем его вес
        store.db.execute(
            """INSERT INTO leaderboard_singles
               (user_id, exercise, weight)
               VALUES(?,?,?)
               ON CONFLICT(user_id, exercise)
               DO UPDATE SET weight=excluded.weight""",
            (uid, exercise, weight)
        )


#составляем топ 5 челов по конкретному упражнению
def top_five(store, exercise):

    #WITH создает временную таблицу results внутри запроса
    #туда собираем результаты из тренек и введенные вручную

    #s это сокращение таблицы sets
    #w это сокращение таблицы workouts

    #round округляет расчетный вес на раз до 2 знаков
    #score это результат по которому строится рейтинг

    #manual показывает откуда взялся результат
    #0 значит результат из обычной трени
    #1 значит чел сам указал вес на один повтор

    #JOIN соединяет подходы с соответствующими тренями
    #берем только законченные трени

    #UNION ALL объединяет результаты тренек
    #и результаты которые челы ввели сами

    #m это таблица участников рейтинга
    #r это временная таблица с результатами

    #соединяем результаты с никами участников рейтинга
    #сортируем от самого большого результата к маленькому
    results = store.db.execute(
        """WITH results AS (
               SELECT s.user_id,
                      round(s.epley, 2) AS score,
                      s.weight,
                      s.reps,
                      0 AS manual,
                      s.id AS entry_id

               FROM sets s
               JOIN workouts w ON w.id=s.workout_id

               WHERE s.exercise=?
               AND w.finished_at IS NOT NULL
               AND s.epley IS NOT NULL

               UNION ALL

               SELECT user_id, weight, weight, 1, 1, 0
               FROM leaderboard_singles
               WHERE exercise=?
           )

           SELECT m.nickname,
                  r.score,
                  r.weight,
                  r.reps,
                  r.manual

           FROM results r
           JOIN leaderboard_members m
           ON m.user_id=r.user_id

           ORDER BY r.score DESC,
                    m.nickname_key,
                    r.manual,
                    r.reps,
                    r.entry_id""",

        #два вопросика поэтому два раза передаем упражнение
        (exercise, exercise)
    )

    #сюда будем складывать пятерку лучших челов
    top = []

    #множество ников которые уже добавили в топ
    #set хранит неповторяющиеся значения
    seen = set()

    #перебираем все полученные результаты
    #они уже отсортированы от лучших к худшим
    for row in results:

        #достаем ник чела
        nickname = row["nickname"]

        #если чел уже есть в топе пропускаем его
        #continue переходит к следующей итерации цикла
        if nickname in seen:
            continue

        #переводим запись из бд в обычный словарь
        result = dict(row)

        #добавляем результат в топ
        top.append(result)

        #запоминаем ник чтобы не добавить чела второй раз
        seen.add(nickname)

        #если набрали 5 челов останавливаем цикл
        if len(top) == 5:
            break

    #возвращаем список лучших участников
    return top
