"""Одна текущая цель на упражнение. Замена получает новый ID для старых кнопок."""

import math

from .store import utcnow


def current(store, uid, exercise):
    return store.one("SELECT * FROM exercise_goals WHERE user_id=? AND exercise=?", (uid, exercise))


def goal_list(store, uid):
    return store.all(
        "SELECT * FROM exercise_goals WHERE user_id=? ORDER BY achieved_at IS NOT NULL, id DESC", (uid,)
    )


def save(store, uid, exercise, weight, reps):
    if not math.isfinite(weight) or not 0 <= weight <= 1000:
        raise ValueError("Вес цели должен быть от 0 до 1000 кг.")
    if type(reps) is not int or not 1 <= reps <= 50:
        raise ValueError("В цели нужно от 1 до 50 повторов.")
    if (exercise["uses_weight"] and weight <= 0) or (not exercise["uses_weight"] and weight != 0):
        raise ValueError("Для упражнения с весом укажи положительный вес, без веса — только повторы.")
    with store.transaction():
        store.db.execute("DELETE FROM exercise_goals WHERE user_id=? AND exercise=?", (uid, exercise["id"]))
        store.db.execute(
            "INSERT INTO exercise_goals(user_id,exercise,weight,reps,created_at) VALUES(?,?,?,?,?)",
            (uid, exercise["id"], weight, reps, utcnow()),
        )
    return current(store, uid, exercise["id"])


def remove(store, uid, goal_id):
    with store.db:
        cursor = store.db.execute("DELETE FROM exercise_goals WHERE user_id=? AND id=?", (uid, goal_id))
    if not cursor.rowcount:
        raise ValueError("Эта цель уже изменена или удалена. Открой список заново.")
