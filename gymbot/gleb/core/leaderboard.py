"""Публичные результаты участников по каждому упражнению в отдельности."""

from .strength import estimate_1rm


def member(store, uid):
    return store.one("SELECT nickname FROM leaderboard_members WHERE user_id=?", (uid,))


def join(store, uid, nickname):
    nickname = nickname.strip()
    if not 1 <= len(nickname) <= 24 or not all(c.isalnum() or c in "_-" for c in nickname):
        raise ValueError("Ник — от 1 до 24 символов. Подойдут буквы, цифры, дефис и подчёркивание.")
    key = nickname.casefold()
    with store.transaction():
        if store.one("SELECT 1 FROM leaderboard_members WHERE nickname_key=? AND user_id!=?", (key, uid)):
            raise ValueError("Этот ник уже занят. Напиши другой.")
        store.db.execute(
            """INSERT INTO leaderboard_members(user_id,nickname,nickname_key) VALUES(?,?,?)
               ON CONFLICT(user_id) DO UPDATE SET nickname=excluded.nickname, nickname_key=excluded.nickname_key""",
            (uid, nickname, key),
        )


def leave(store, uid):
    with store.db:
        store.db.execute("DELETE FROM leaderboard_members WHERE user_id=?", (uid,))


def single(store, uid, exercise):
    return store.one("SELECT weight FROM leaderboard_singles WHERE user_id=? AND exercise=?", (uid, exercise))


def save_single(store, uid, exercise, weight):
    # Для одного повтора результат равен самому весу.
    weight = estimate_1rm(weight, 1)
    with store.transaction():
        if not member(store, uid):
            raise ValueError("Сначала выбери «Участвовать» и задай ник.")
        store.db.execute(
            """INSERT INTO leaderboard_singles(user_id,exercise,weight) VALUES(?,?,?)
               ON CONFLICT(user_id,exercise) DO UPDATE SET weight=excluded.weight""",
            (uid, exercise, weight),
        )


def top_five(store, exercise):
    results = store.db.execute(
        """WITH results AS (
               SELECT s.user_id, round(s.epley, 2) AS score, s.weight, s.reps, 0 AS manual, s.id AS entry_id
               FROM sets s JOIN workouts w ON w.id=s.workout_id
               WHERE s.exercise=? AND w.finished_at IS NOT NULL AND s.epley IS NOT NULL
               UNION ALL
               SELECT user_id, weight, weight, 1, 1, 0 FROM leaderboard_singles WHERE exercise=?
           )
           SELECT m.nickname, r.score, r.weight, r.reps, r.manual
           FROM results r JOIN leaderboard_members m ON m.user_id=r.user_id
           ORDER BY r.score DESC, m.nickname_key, r.manual, r.reps, r.entry_id""",
        (exercise, exercise),
    )
    # Результаты уже отсортированы: первое появление ника — его лучший подход.
    top = []
    seen = set()
    for row in results:
        if row["nickname"] in seen:
            continue
        top.append(dict(row))
        seen.add(row["nickname"])
        if len(top) == 5:
            break
    return top
