"""Одна общая цель на пару друзей до конца выбранной недели."""

from datetime import datetime, time, timedelta, timezone

from .friends import require_friends
from .store import monday, utcnow


def current(store, uid, other):
    pair = require_friends(store, uid, other)
    return store.one(
        "SELECT * FROM shared_goals WHERE first_id=? AND second_id=? AND expires_at>?",
        (*pair, utcnow()),
    )


def propose(store, uid, other, target):
    if target not in (1, 2, 3):
        raise ValueError("Выбери от одного до трёх посещений.")
    with store.transaction():
        if current(store, uid, other):
            raise ValueError("У вашей пары уже есть цель на эту неделю. Открой её в дневнике друга.")
        first, second = sorted((uid, other))
        local = store.local_now(uid)
        week = monday(local.date())
        end = datetime.combine(week + timedelta(days=7), time.min, tzinfo=local.tzinfo)
        # У нового предложения свой ID, поэтому старые кнопки не могут его принять.
        store.db.execute("DELETE FROM shared_goals WHERE first_id=? AND second_id=?", (first, second))
        cursor = store.db.execute(
            """INSERT INTO shared_goals(first_id,second_id,sender,week_start,expires_at,target)
               VALUES(?,?,?,?,?,?)""",
            (first, second, uid, week.isoformat(), end.astimezone(timezone.utc).isoformat(), target),
        )
        return store.one("SELECT * FROM shared_goals WHERE id=?", (cursor.lastrowid,))


def respond(store, uid, goal_id, accept):
    with store.transaction():
        goal = store.one(
            """SELECT * FROM shared_goals WHERE id=? AND ? IN (first_id, second_id)
               AND sender!=? AND accepted=0 AND expires_at>?""",
            (goal_id, uid, uid, utcnow()),
        )
        if not goal:
            raise ValueError("Предложение уже закрыто или адресовано другому человеку.")
        if accept:
            store.db.execute("UPDATE shared_goals SET accepted=1 WHERE id=?", (goal_id,))
        else:
            store.db.execute("DELETE FROM shared_goals WHERE id=?", (goal_id,))
        return goal["sender"]


def active_for(store, uid):
    return store.all(
        """SELECT * FROM shared_goals WHERE ? IN (first_id, second_id)
           AND accepted=1 AND expires_at>? ORDER BY id""",
        (uid, utcnow()),
    )
