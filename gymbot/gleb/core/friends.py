"""Приглашения, двусторонняя дружба и доступная друзьям часть дневника."""

import secrets

from .store import monday


def new_invite(store, owner):
    token = secrets.token_urlsafe(18)
    with store.db:
        store.db.execute("INSERT OR REPLACE INTO friend_invites(owner, token) VALUES(?, ?)", (owner, token))
    return token


def inviter(store, uid, token):
    owner = store.one(
        "SELECT u.id, u.name FROM friend_invites i JOIN users u ON u.id=i.owner WHERE i.token=?",
        (token,),
    )
    if owner is None:
        raise ValueError("Ссылка уже использована или заменена. Попроси новое приглашение.")
    if owner["id"] == uid:
        raise ValueError("Это твоё приглашение. Отправь ссылку другу.")
    pair = sorted((uid, owner["id"]))
    if store.one("SELECT 1 FROM friends WHERE first_id=? AND second_id=?", pair):
        raise ValueError("Вы уже друзья.")
    return owner


def accept(store, uid, token):
    with store.transaction():
        owner = inviter(store, uid, token)
        store.db.execute("INSERT INTO friends VALUES(?, ?)", sorted((uid, owner["id"])))
        store.db.execute("DELETE FROM friend_invites WHERE token=?", (token,))
    return owner


def remove(store, uid, other_id):
    with store.db:
        store.db.execute("DELETE FROM friends WHERE first_id=? AND second_id=?", sorted((uid, other_id)))


def friend_list(store, uid):
    return store.all(
        """SELECT id, name FROM users WHERE id IN (
            SELECT second_id FROM friends WHERE first_id=?
            UNION ALL SELECT first_id FROM friends WHERE second_id=?
        ) ORDER BY name, id""",
        (uid, uid),
    )


def require_friends(store, viewer, other_id):
    pair = sorted((viewer, other_id))
    if not store.one("SELECT 1 FROM friends WHERE first_id=? AND second_id=?", pair):
        raise ValueError("Доступно только подтверждённым друзьям.")
    return pair


def gym_days(store, uid, week):
    return store.one(
        """SELECT COUNT(DISTINCT local_day) AS days FROM workouts
           WHERE user_id=? AND finished_at IS NOT NULL AND week_start=? AND location='gym'""",
        (uid, week),
    )["days"]


def progress(store, viewer, other_id):
    require_friends(store, viewer, other_id)
    week = monday(store.local_now(other_id).date()).isoformat()
    recent = store.all(
        """SELECT id, local_day, location FROM workouts WHERE user_id=? AND finished_at IS NOT NULL
           ORDER BY finished_at DESC, id DESC LIMIT 5""",
        (other_id,),
    )
    for workout in recent:
        rows = store.all(
            "SELECT exercise FROM sets WHERE workout_id=? GROUP BY exercise ORDER BY MIN(id)",
            (workout.pop("id"),),
        )
        workout["exercises"] = [row["exercise"] for row in rows]
    return gym_days(store, other_id, week), recent
