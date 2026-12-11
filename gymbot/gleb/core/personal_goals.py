#СОЗДАЁТ, ЗАМЕНЯЕТ, УДАЛЯЕТ И ПОЛУЧАЕТ ЛИЧНЫЕ ЦЕЛИ ПОЛЬЗОВАТЕЛЯ ПО ВЕСУ И КОЛИЧЕСТВУ ПОВТОРЕНИЙ В КОНКРЕТНОМ УПРАЖНЕНИИ
import math  #для проверки чисел

#берем функцию для получения текущего времени
from .store import utcnow


#достаем текущую цель чела по упражнению
#uid это айди чела, exercise это айди упражнения
def current(store, uid, exercise):

    #ищем цель по айди чела и упражнения
    goal = store.one(
        """SELECT * FROM exercise_goals
           WHERE user_id=? AND exercise=?""",
        (uid, exercise)
    )

    #возвращаем цель или None если ее нет
    return goal


#достаем список всех личных целей чела
def goal_list(store, uid):

    #achieved_at это время выполнения цели
    #если там NULL значит цель еще не выполнена
    #сначала показываем невыполненные цели потом выполненные
    #DESC сортирует по айди от новых к старым
    goals = store.all(
        """SELECT * FROM exercise_goals
           WHERE user_id=?
           ORDER BY achieved_at IS NOT NULL, id DESC""",
        (uid,)
    )

    return goals


#создаем или заменяем личную цель
#exercise это словарь с данными упражнения
#weight это желаемый вес, reps это колво повторов
def save(store, uid, exercise, weight, reps):

    #isfinite чекает что число не бесконечность и не NaN
    if not math.isfinite(weight):
        raise ValueError("Вес цели должен быть от 0 до 1000 кг.")

    #чекаем допустимые значения веса
    if weight < 0 or weight > 1000:
        raise ValueError("Вес цели должен быть от 0 до 1000 кг.")

    #чекаем что колво повторов это целое число
    if type(reps) is not int:
        raise ValueError("В цели нужно от 1 до 50 повторов.")

    #чекаем допустимое колво повторов
    if reps < 1 or reps > 50:
        raise ValueError("В цели нужно от 1 до 50 повторов.")

    #достаем из словаря используется ли вес в упражнении
    #True если упражнение с весом
    #False если упражнение без веса
    uses_weight = exercise["uses_weight"]

    #если упражнение с весом то вес должен быть больше нуля
    if uses_weight and weight <= 0:
        raise ValueError("Для упражнения с весом укажи положительный вес, без веса — только повторы.")

    #если упражнение без веса то вес должен быть равен нулю
    if not uses_weight and weight != 0:
        raise ValueError("Для упражнения с весом укажи положительный вес, без веса — только повторы.")

    #достаем айди упражнения из словаря
    exercise_id = exercise["id"]

    #получаем текущее время создания цели
    #время берем внутри транзакции
    with store.transaction():

        #удаляем старую цель по этому упражнению
        #у чела может быть только одна цель на упражнение
        store.db.execute(
            """DELETE FROM exercise_goals
               WHERE user_id=? AND exercise=?""",
            (uid, exercise_id)
        )

        now = utcnow()

        #создаем новую цель
        #записываем айди чела, упражнение, вес, повторы и время
        store.db.execute(
            """INSERT INTO exercise_goals
               (user_id, exercise, weight, reps, created_at)
               VALUES(?,?,?,?,?)""",
            (uid, exercise_id, weight, reps, now)
        )

    #достаем только что созданную цель
    goal = current(store, uid, exercise_id)

    return goal


#удаляем личную цель
#goal_id это уникальный айди цели
def remove(store, uid, goal_id):

    with store.db:

        #удаляем цель по ее айди и айди владельца
        #чтобы чел не мог удалить чужую цель
        cursor = store.db.execute(
            """DELETE FROM exercise_goals
               WHERE user_id=? AND id=?""",
            (uid, goal_id)
        )

    #rowcount показывает колво затронутых записей
    #если ничего не удалили значит такой цели уже нет
    if not cursor.rowcount:
        raise ValueError("Эта цель уже изменена или удалена. Открой список заново.")
