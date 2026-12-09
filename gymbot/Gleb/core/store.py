from __future__ import annotations

import json
import math
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from .restrictions import INDIVIDUAL_PLAN_NOTICE, requires_individual_plan
from .strength import estimate_1rm


def monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def in_reminder_window(local, clock):
    hour, minute = map(int, clock.split(":"))
    scheduled = hour * 60 + minute
    current = local.hour * 60 + local.minute
    return 0 <= current - scheduled < 60


class Store:
    def __init__(self, path: str | Path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))

        # Older workouts have no reliable location; keep it NULL.
        columns = self.all("PRAGMA table_info(workouts)")
        if "location" not in {column["name"] for column in columns}:
            with self.db:
                self.db.execute("ALTER TABLE workouts ADD COLUMN location TEXT")

        # Older versions required a value in this profile column.
        self._legacy_coach = any(row["name"] == "coach" for row in self.all("PRAGMA table_info(users)"))

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def close(self):
        self.db.close()

    def one(self, sql, args=()):
        row = self.db.execute(sql, args).fetchone()
        return dict(row) if row else None

    def all(self, sql, args=()):
        return [dict(row) for row in self.db.execute(sql, args).fetchall()]

    def user(self, uid: int):
        result = self.one("SELECT * FROM users WHERE id=?", (uid,))
        if result:
            for field in ("pain", "weekdays"):
                result[field] = json.loads(result[field])
        return result

    def register(self, uid: int, name: str, profile: dict):
        schedules = {1: [2], 2: [0, 3], 3: [0, 2, 4], 4: [0, 1, 3, 5]}
        now = utcnow()
        pain = profile["pain"]
        legacy_column = ",coach" if self._legacy_coach else ""
        legacy_value = ",'bro'" if self._legacy_coach else ""
        with self.db:
            self.db.execute(
                f"""INSERT INTO users
                (id,name,sex,experience,location,days,goal,weight,height,pain,pain_since,weekdays,created_at{legacy_column})
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?{legacy_value}) ON CONFLICT(id) DO NOTHING""",
                (
                    uid,
                    name,
                    profile["sex"],
                    profile["experience"],
                    profile["location"],
                    profile["days"],
                    profile["goal"],
                    profile["weight"],
                    profile["height"],
                    json.dumps(pain),
                    now if pain else None,
                    json.dumps(schedules[profile["days"]]),
                    now,
                ),
            )

    def update_user(self, uid, **fields):
        allowed = {
            "experience",
            "weight",
            "pain",
            "pain_since",
            "timezone",
            "weekdays",
            "days",
            "reminder_time",
            "reminders",
        }
        if not fields or not fields.keys() <= allowed:
            raise ValueError("Недопустимое изменение профиля")
        if "experience" in fields and fields["experience"] not in {"new", "some", "advanced"}:
            raise ValueError("Неизвестный уровень нагрузки")
        if "experience" in fields and self.active(uid):
            raise ValueError("Сначала заверши тренировку, затем поменяй уровень нагрузки.")
        for key in ("pain", "weekdays"):
            if key in fields:
                fields[key] = json.dumps(fields[key])
        with self.db:
            self.db.execute(
                f"UPDATE users SET {','.join(key + '=?' for key in fields)} WHERE id=?",
                (*fields.values(), uid),
            )

    def local_now(self, uid, now: datetime | None = None) -> datetime:
        return (now or datetime.now(timezone.utc)).astimezone(ZoneInfo(self.user(uid)["timezone"]))

    def active(self, uid):
        return self.one("SELECT * FROM workouts WHERE user_id=? AND finished_at IS NULL", (uid,))

    def completed_count(self, uid):
        return self.one(
            "SELECT COUNT(*) AS n FROM workouts WHERE user_id=? AND finished_at IS NOT NULL", (uid,)
        )["n"]

    def start_workout(self, uid, program: str, now: datetime | None = None):
        if active := self.active(uid):
            return active
        local = self.local_now(uid, now)
        week = monday(local.date()).isoformat()
        with self.db:
            cursor = self.db.execute(
                """INSERT INTO workouts
                (user_id,program,started_at,local_day,week_start,location) VALUES(?,?,?,?,?,?)""",
                (
                    uid,
                    program,
                    (now or datetime.now(timezone.utc)).isoformat(),
                    local.date().isoformat(),
                    week,
                    self.user(uid)["location"],
                ),
            )
        return self.one("SELECT * FROM workouts WHERE id=?", (cursor.lastrowid,))

    def add_set(self, uid, exercise: dict, weight: float, reps: int, submission_key: str):
        if (
            not math.isfinite(weight)
            or not 0 <= weight <= 1000
            or type(reps) is not int
            or not 1 <= reps <= 50
        ):
            raise ValueError("Вес: 0–1000 кг, повторы: 1–50")
        if exercise["uses_weight"] and weight == 0:
            raise ValueError("Для упражнения с отягощением укажи вес больше нуля")
        user = self.user(uid)
        if requires_individual_plan(user["pain"]):
            raise ValueError(INDIVIDUAL_PLAN_NOTICE)
        if set(user["pain"]).intersection(exercise["loads"]):
            raise ValueError("Упражнение исключено в режиме «болит»")
        if user["location"] not in exercise["locations"]:
            raise ValueError("Упражнение недоступно для выбранного места тренировки")
        estimated = exercise["uses_weight"] and 1 <= reps <= 12 and weight > 0
        epley = estimate_1rm(weight, reps) if estimated else None
        brzycki = estimate_1rm(weight, reps, "brzycki") if estimated else None
        old_best = self.one(
            "SELECT MAX(epley) AS best FROM sets WHERE user_id=? AND exercise=?", (uid, exercise["id"])
        )["best"]
        with self.transaction():
            duplicate = self.one("SELECT id FROM sets WHERE submission_key=?", (submission_key,))
            if duplicate:
                return {"duplicate": True}
            workout = self.active(uid)
            if not workout:
                raise ValueError("Сначала начни тренировку")
            cursor = self.db.execute(
                """INSERT INTO sets
                (workout_id,user_id,exercise,muscle_group,weight,reps,epley,brzycki,body_weight,submission_key,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    workout["id"],
                    uid,
                    exercise["id"],
                    exercise["group"],
                    weight,
                    reps,
                    epley,
                    brzycki,
                    user["weight"],
                    submission_key,
                    utcnow(),
                ),
            )
            reached_goal = self.one(
                """SELECT * FROM exercise_goals WHERE user_id=? AND exercise=?
                   AND achieved_at IS NULL AND weight<=? AND reps<=?""",
                (uid, exercise["id"], weight, reps),
            )
            if reached_goal:
                achieved_at = utcnow()
                self.db.execute(
                    "UPDATE exercise_goals SET achieved_at=?,achieved_set_id=? WHERE id=?",
                    (achieved_at, cursor.lastrowid, reached_goal["id"]),
                )
                reached_goal.update(achieved_at=achieved_at, achieved_set_id=cursor.lastrowid)
        return {
            "duplicate": False,
            "epley": epley,
            "brzycki": brzycki,
            "pr": epley is not None and (old_best is None or epley > old_best + 0.001),
            "reached_goal": reached_goal,
        }

    def finish_workout(self, uid, wellbeing: int, note: str = "", now: datetime | None = None):
        if type(wellbeing) is not int or not 1 <= wellbeing <= 5:
            raise ValueError("Самочувствие: от 1 до 5")
        workout = self.active(uid)
        if not workout:
            raise ValueError("Нет активной тренировки")
        if not self.one("SELECT id FROM sets WHERE workout_id=?", (workout["id"],)):
            raise ValueError("В тренировке нет подходов")
        # Attribute sessions crossing midnight to completion day.
        local = self.local_now(uid, now)
        day, week = local.date().isoformat(), monday(local.date()).isoformat()
        with self.transaction():
            closed = self.db.execute(
                "UPDATE workouts SET finished_at=?,wellbeing=?,note=?,local_day=?,week_start=? WHERE id=? AND finished_at IS NULL",
                (
                    (now or datetime.now(timezone.utc)).isoformat(),
                    wellbeing,
                    note[:500],
                    day,
                    week,
                    workout["id"],
                ),
            )
            if not closed.rowcount:
                raise ValueError("Тренировка уже завершена")
            return self.completed_count(uid)

    def cancel_empty(self, uid):
        with self.db:
            self.db.execute(
                """DELETE FROM workouts WHERE user_id=? AND finished_at IS NULL
                AND NOT EXISTS (SELECT 1 FROM sets WHERE workout_id=workouts.id)""",
                (uid,),
            )

    def weekly_stats(self, uid, today: date | None = None):
        current = monday(today or self.local_now(uid).date())
        rows = []
        for offset in range(7, -1, -1):
            week = (current - timedelta(weeks=offset)).isoformat()
            volume = self.one(
                """SELECT COALESCE(SUM(s.weight*s.reps),0) AS volume FROM sets s
                JOIN workouts w ON w.id=s.workout_id WHERE w.user_id=? AND w.week_start=? AND w.finished_at IS NOT NULL""",
                (uid, week),
            )["volume"]
            health = self.one(
                """SELECT AVG(wellbeing) AS wellbeing,COUNT(*) AS count FROM workouts
                WHERE user_id=? AND week_start=? AND finished_at IS NOT NULL""",
                (uid, week),
            )
            rows.append({"week": week, "volume": volume, **health})
        return rows

    def due_reminders(self, now: datetime):
        result = []
        for row in self.all("SELECT id FROM users WHERE reminders=1"):
            uid = row["id"]
            user, local = self.user(uid), self.local_now(uid, now)
            day = local.date().isoformat()
            # Deliver within one hour; no 3 a.m. catch-up after a long outage.
            done = self.one(
                "SELECT id FROM workouts WHERE user_id=? AND local_day=? AND finished_at IS NOT NULL",
                (uid, day),
            )
            active = self.active(uid)
            active_today = (
                active
                and datetime.fromisoformat(active["started_at"]).astimezone(ZoneInfo(user["timezone"])).date()
                == local.date()
            )
            if (
                local.weekday() in user["weekdays"]
                and in_reminder_window(local, user["reminder_time"])
                and not done
                and not active_today
            ):
                last = self.one("SELECT MAX(finished_at) AS last FROM workouts WHERE user_id=?", (uid,))[
                    "last"
                ]
                last = datetime.fromisoformat(last or user["created_at"])
                absent = (now.astimezone(timezone.utc) - last.astimezone(timezone.utc)).days >= 7
                result.append((uid, day, "absent" if absent else "reminder"))
            if user["pain"] and user["pain_since"] and 9 <= local.hour < 21:
                since = (
                    datetime.fromisoformat(user["pain_since"]).astimezone(ZoneInfo(user["timezone"])).date()
                )
                last_review = self.one(
                    "SELECT MAX(local_day) AS day FROM deliveries WHERE user_id=? AND kind='pain_review'",
                    (uid,),
                )["day"]
                baseline = max(since, date.fromisoformat(last_review)) if last_review else since
                if (local.date() - baseline).days >= 14:
                    result.append((uid, day, "pain_review"))
        return [
            (uid, day, kind)
            for uid, day, kind in result
            if not self.one(
                "SELECT 1 FROM deliveries WHERE user_id=? AND local_day=? AND kind=?", (uid, day, kind)
            )
        ]

    def mark_delivery(self, uid, day, kind):
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO deliveries VALUES(?,?,?)", (uid, day, kind))

    def delete_user(self, uid):
        with self.db:
            self.db.execute("DELETE FROM users WHERE id=?", (uid,))

    def saved_tips(self, uid):
        rows = self.all("SELECT tip_id FROM saved_tips WHERE user_id=? ORDER BY tip_id", (uid,))
        return [row["tip_id"] for row in rows]

    def set_tip_saved(self, uid, tip_id, saved):
        with self.db:
            if saved:
                self.db.execute("INSERT OR IGNORE INTO saved_tips VALUES(?, ?)", (uid, tip_id))
            else:
                self.db.execute("DELETE FROM saved_tips WHERE user_id=? AND tip_id=?", (uid, tip_id))

    def exercise_history(self, user_id, exercise_id):
        """Return completed sessions for one exercise, oldest first."""
        return self.all(
            """SELECT w.local_day AS day,
                      COUNT(*) AS sets,
                      SUM(s.reps) AS reps,
                      SUM(s.weight * s.reps) AS volume,
                      MAX(s.epley) AS best_1rm
               FROM sets s
               JOIN workouts w ON w.id = s.workout_id
               WHERE w.user_id = ? AND s.exercise = ?
                 AND w.finished_at IS NOT NULL
               GROUP BY w.id
               ORDER BY julianday(w.finished_at), w.id""",
            (user_id, exercise_id),
        )

    def workout_summary(self, uid, workout_id=None):
        if workout_id is None:
            workout = self.one(
                """SELECT * FROM workouts WHERE user_id=? AND finished_at IS NOT NULL
                ORDER BY julianday(finished_at) DESC, id DESC LIMIT 1""",
                (uid,),
            )
        else:
            workout = self.one(
                "SELECT * FROM workouts WHERE user_id=? AND id=? AND finished_at IS NOT NULL",
                (uid, workout_id),
            )
        if workout is None:
            return None

        exercises = self.all(
            """SELECT exercise, COUNT(*) AS sets, SUM(reps) AS reps,
            SUM(weight * reps) AS volume, MAX(epley) AS best_1rm
            FROM sets WHERE workout_id=? GROUP BY exercise ORDER BY MIN(id)""",
            (workout["id"],),
        )
        for exercise in exercises:
            metric = "volume" if exercise["volume"] > 0 else "reps"
            previous = self.one(
                """SELECT w.local_day AS day, COUNT(*) AS sets, SUM(s.reps) AS reps, SUM(s.weight * s.reps) AS volume
                FROM sets s JOIN workouts w ON w.id=s.workout_id
                WHERE w.user_id=? AND s.exercise=? AND w.finished_at IS NOT NULL
                  AND (julianday(w.finished_at), w.id) < (julianday(?), ?)
                GROUP BY w.id ORDER BY julianday(w.finished_at) DESC, w.id DESC LIMIT 1""",
                (uid, exercise["exercise"], workout["finished_at"], workout["id"]),
            )
            # An entry with external weight cannot be compared to an entry without it.
            if previous and (previous["volume"] > 0) != (exercise["volume"] > 0):
                previous = None
            exercise["metric"] = metric
            exercise["previous"] = previous
            exercise["change"] = round(exercise[metric] - previous[metric], 2) if previous else None

        return {
            "id": workout["id"],
            "day": workout["local_day"],
            "wellbeing": workout["wellbeing"],
            "exercises": exercises,
        }
