#ВЗАИМОДЕЙСТВИЕ PYTHON С БД, РЕГИСТРАЦИЮ ПОЛЬЗОВАТЕЛЕЙ, СОХРАНЕНИЕ ТРЕНИРОВОК И ПОДХОДОВ, ПОЛУЧЕНИЕ И ИЗМЕНЕНИЕ ДАННЫХ, ПОДСЧЁТ СТАТИСТИКИ И ДОСТИЖЕНИЙ
import json  #списки в текст и обратно
import math  #чекаем числа
import sqlite3  #работа с бд
from contextlib import contextmanager  #для транзакций
from datetime import datetime, timedelta, timezone  #даты и время
from pathlib import Path  #пути к файлам
from zoneinfo import ZoneInfo  #часовые пояса

#берем проверку ограничений и текст предупреждения из restrictions.py
from .restrictions import INDIVIDUAL_PLAN_NOTICE, requires_individual_plan
#берем расчет максимального веса на один повтор
from .strength import estimate_1rm


#находим дату начала недели
def monday(day):
    number = day.weekday()
    return day - timedelta(days=number)


#текущее время для записи в бд
def utcnow():
    now = datetime.now(timezone.utc)
    #переводим дату и время в строку для хранения в бд
    return now.isoformat()


#чекаем пора ли напоминать о трене
def in_reminder_window(local, clock):
    #делаем типо 18:30
    hours, minutes = clock.split(":")
    hour = int(hours)
    minute = int(minutes)
    scheduled = hour * 60 + minute
    #сколько минут с полуночи прошло сейчас
    current = local.hour * 60 + local.minute
    #сколько минут прошло с назначенного времени
    difference = current - scheduled
    return 0 <= difference < 60


#все основные действия с бд
class Store:
    #инит запускается сам при создании Store, self это сам объект
    def __init__(self, path):
        #берем папку где будет бд, создаем ее если ее нет
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        #открываем файл бд, если его нет sqlite создаст его
        self.db = sqlite3.connect(str(path), timeout=10)
        #чтобы брать данные по названиям столбцов
        self.db.row_factory = sqlite3.Row
        #включаем связи таблиц и каскадное удаление
        self.db.execute("PRAGMA foreign_keys=ON")
        #находим schema.sql рядом с этим файлом, __file__ это путь к store.py
        schema = Path(__file__).with_name("schema.sql")
        #read_text читает текст, executescript выполняет все SQL команды из него
        self.db.executescript(schema.read_text(encoding="utf-8"))

    #если все гуд сохраняем изменения
    #дает возможность писать with store.transaction()
    @contextmanager
    def transaction(self):
        #начинаем транзакцию и занимаем право на запись в бд
        self.db.execute("BEGIN IMMEDIATE")
        #пробуем выполнить операции с бд
        try:
            #тут выполняется код который написан внутри with
            yield
            #если ошибок не было сохраняем все изменения
            self.db.commit()
        #если при выполнении кода возникла ошибка
        except Exception:
            #отменяем все изменения этой транзакции
            self.db.rollback()
            #передаем ошибку дальше чтобы прога знала что что-то пошло не так
            raise

    #закрываем соединение с бд
    def close(self):
        #больше не работаем с этим подключением
        self.db.close()

    #достаем одну запись из бд
    #sql это текст запроса, args это значения которые подставляются
    def one(self, sql, args=()):
        #execute выполняет запрос, fetchone берет первую строку
        row = self.db.execute(sql, args).fetchone()
        if row:
            #превращаем строку бд в обычный словарь Python
            return dict(row)
        #если ничего не нашли возвращаем None
        return None

    #достаем все подходящие записи
    def all(self, sql, args=()):
        #fetchall берет сразу все строки которые подошли под запрос
        rows = self.db.execute(sql, args).fetchall()
        result = []
        for row in rows:
            #каждую запись превращаем в словарь и кидаем в список
            result.append(dict(row))
        return result

    #достаем анкету чела по айди
    def user(self, uid):
        #SELECT * берет все столбцы, WHERE id=? ищет нужного чела
        result = self.one("SELECT * FROM users WHERE id=?", (uid,))
        if result:
            #ограничения и дни трени в бд лежат как текст
            for field in ("pain", "weekdays"):
                #переводим текст JSON обратно в список Python
                result[field] = json.loads(result[field])
        return result

    #регаем нового чела
    def register(self, uid, name, profile):
        #дни тренировок в зависимости от кол-ва тренек
        #ключ это кол-во тренек, значение это номера дней недели
        schedules = {1: [2], 2: [0, 3], 3: [0, 2, 4], 4: [0, 1, 3, 5],
                     5: [0, 1, 2, 4, 5], 6: [0, 1, 2, 3, 4, 5], 7: list(range(7))}
        #запоминаем
        now = utcnow()
        pain = profile["pain"]
        #with сам сохраняет изменения
        with self.db:
            #INSERT добавляет чела, вопросики заменяются значениями из кортежа ниже; coach оставлен для структуры бд
            self.db.execute(
                """INSERT INTO users
                (id,name,sex,experience,location,days,goal,weight,height,pain,weekdays,created_at,coach)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,'bro') ON CONFLICT(id) DO NOTHING""",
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
                    #список болей переводим в текст для бд
                    json.dumps(pain),
                    #по кол-ву тренек берем расписание и тоже переводим в текст
                    json.dumps(schedules[profile["days"]]),
                    now,
                ),
            )

    #меняем данные анкеты
    #**fields собирает переданные изменения в словарь
    def update_user(self, uid, **fields):
        #список полей которые чел может менять, другие менять нельзя
        allowed = {
            "experience",
            "weight",
            "pain",
            "timezone",
            "weekdays",
            "days",
            "reminder_time",
            "reminders",
        }
        if not fields:
            #передаем ошибку 
            raise ValueError("Недопустимое изменение профиля")
        #перебираем названия переданных полей
        for key in fields:
            if key not in allowed:
                raise ValueError("Недопустимое изменение профиля")
        #уровень
        if "experience" in fields and fields["experience"] not in {"new", "some", "advanced"}:
            #передаем ошибку
            raise ValueError("Неизвестный уровень нагрузки")
        #не меняем уровень нагрузки пока идет треня
        if "experience" in fields and self.active(uid):
            #передаем ошибку
            raise ValueError("Сначала заверши тренировку, затем поменяй уровень нагрузки.")
        #эти два поля надо сохранить как текст JSON
        for key in ("pain", "weekdays"):
            if key in fields:
                fields[key] = json.dumps(fields[key])
        #собираем названия полей и значения для запроса
        changes = []
        values = []
        #перебираем названия переданных полей
        for key in fields:
            #получится например weight=?
            changes.append(key + "=?")
            #сюда кладем новое значение например 80
            values.append(fields[key])
        #айди идет последним потому что последний вопросик в WHERE id=?
        values.append(uid)
        #join склеивает поля через запятую, UPDATE меняет только нужную запись
        sql = "UPDATE users SET " + ",".join(changes) + " WHERE id=?"
        #with сам сохраняет изменения
        with self.db:
            self.db.execute(sql, values)

    #время по часовому поясу
    #now можно передать вручную, None значит не передали
    def local_now(self, uid, now: datetime | None = None):
        #если время не передано берем текущее UTC
        if now is None:
            now = datetime.now(timezone.utc)
        #достаем анкету чела
        user = self.user(uid)
        #переводим UTC в часовой пояс из анкеты
        return now.astimezone(ZoneInfo(user["timezone"]))

    def active(self, uid):
        #finished_at IS NULL значит у трени еще нет времени окончания
        return self.one("SELECT * FROM workouts WHERE user_id=? AND finished_at IS NULL", (uid,))

    #считаем сколько тренек чел закончил
    def completed_count(self, uid):
        #COUNT считает строки, AS n дает результату название n
        return self.one(
            "SELECT COUNT(*) AS n FROM workouts WHERE user_id=? AND finished_at IS NOT NULL", (uid,)
        )["n"]

    #начинаем треню если еще нет активной
    def start_workout(self, uid, program, now: datetime | None = None):
        #проверяем есть ли уже открытая треня
        active = self.active(uid)
        #если да то возвращаем ее вместо создания второй
        if active:
            return active
        #берем местное время пользователя
        local = self.local_now(uid, now)
        #находим дату понедельника для недельной статистики
        week = monday(local.date()).isoformat()
        #with сам сохраняет изменения
        with self.db:
            #создаем запись новой трени; время окончания пока пустое
            cursor = self.db.execute(
                """INSERT INTO workouts
                (user_id,program,started_at,local_day,week_start,location) VALUES(?,?,?,?,?,?)""",
                (
                    uid,
                    program,
                    #если now не передали берем текущее время UTC
                    (now or datetime.now(timezone.utc)).isoformat(),
                    #местная дата трени нужна чтобы правильно считать дни
                    local.date().isoformat(),
                    week,
                    self.user(uid)["location"],
                ),
            )
        #lastrowid это айди только что добавленной записи
        return self.one("SELECT * FROM workouts WHERE id=?", (cursor.lastrowid,))

    #добавляем подход и чекаем личный рекорд
    def add_set(self, uid, exercise, weight, reps, submission_key):
        #чекаем вес и кол-во повторов
        #isfinite отсекает бесконечность
        if not math.isfinite(weight) or weight < 0 or weight > 1000:
            #передаем ошибку дальше 
            raise ValueError("Вес: 0–1000 кг, повторы: 1–50")
        if type(reps) != int or reps < 1 or reps > 50:
            #передаем ошибку дальше
            raise ValueError("Вес: 0–1000 кг, повторы: 1–50")
        if exercise["uses_weight"] and weight == 0:
            #передаем ошибку дальше
            raise ValueError("Для упражнения с отягощением укажи вес больше нуля")
        #достаем анкету чела
        user = self.user(uid)
        #при серьезных ограничениях бот не подбирает нагрузку
        if requires_individual_plan(user["pain"]):
            #передаем ошибку дальше
            raise ValueError(INDIVIDUAL_PLAN_NOTICE)
        #чекаем каждое ограничение из анкеты
        for problem in user["pain"]:
            #если упражнение нагружает проблемную часть тела не даем его записать
            if problem in exercise["loads"]:
                raise ValueError("Упражнение исключено в режиме «болит»")
        #чекаем можно ли делать упражнение дома или в зале
        if user["location"] not in exercise["locations"]:
            #передаем ошибку дальше
            raise ValueError("Упражнение недоступно для выбранного места тренировки")
        #1рм считаем только для подходов с весом до 12 повторов
        estimated = exercise["uses_weight"] and 1 <= reps <= 12 and weight > 0
        #если 1рм считать нельзя значения останутся пустыми
        epley = None
        brzycki = None
        #если подходят используем обе формулы
        if estimated:
            epley = estimate_1rm(weight, reps)
            brzycki = estimate_1rm(weight, reps, "brzycki")
        #достаем прошлый лучший результат
        #MAX достает самый большой расчетный 1рм по этому упражнению
        old_best = self.one(
            "SELECT MAX(epley) AS best FROM sets WHERE user_id=? AND exercise=?", (uid, exercise["id"])
        )["best"]
        #все изменения внутри блока сохраняются
        with self.transaction():
            #чтобы один подход не записался два раза
            #submission_key это уникальный ключ отправки подхода
            duplicate = self.one("SELECT id FROM sets WHERE submission_key=?", (submission_key,))
            #если такой ключ уже записан сообщаем что это повтор
            if duplicate:
                return {"duplicate": True}
            workout = self.active(uid)
            #нельзя записать подход если чел не начал треню
            if not workout:
                raise ValueError("Сначала начни тренировку")
            #записываем подход со всеми данными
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
            #чекаем выполнил ли чел личную цель
            #ищем невыполненную цель где нужный вес и повторы не больше сделанных
            reached_goal = self.one(
                """SELECT * FROM exercise_goals WHERE user_id=? AND exercise=?
                   AND achieved_at IS NULL AND weight<=? AND reps<=?""",
                (uid, exercise["id"], weight, reps),
            )
            #если цель найдена значит чел ее выполнил этим подходом
            if reached_goal:
                #запоминаем время выполнения цели
                achieved_at = utcnow()
                #пишем в бд время выполнения и айди подхода
                self.db.execute(
                    "UPDATE exercise_goals SET achieved_at=?,achieved_set_id=? WHERE id=?",
                    (achieved_at, cursor.lastrowid, reached_goal["id"]),
                )
                #обновляем и сам словарь чтобы вернуть свежие данные в бота
                reached_goal.update(achieved_at=achieved_at, achieved_set_id=cursor.lastrowid)
        #возвращаем словарь с результатами для интерфейса бота
        return {
            "duplicate": False,
            "epley": epley,
            "brzycki": brzycki,
            "pr": epley is not None and (old_best is None or epley > old_best + 0.001),
            "reached_goal": reached_goal,
        }

    #заканчиваем треню и сохраняем итоги
    def finish_workout(
        self,
        uid,
        wellbeing: int | None = None,
        note: str = "",
        now: datetime | None = None,
    ):
        #самочувствие можно не указывать
        if wellbeing is not None:
            #если указали то оценка должна быть от 1 до 5
            if type(wellbeing) is not int or not 1 <= wellbeing <= 5:
                raise ValueError("Самочувствие: от 1 до 5")

        #ищем открытую треню которую надо закончить
        workout = self.active(uid)
        #если открытой трени нет закрывать нечего
        if not workout:
            #передаем ошибку дальше
            raise ValueError("Нет активной тренировки")

        #берем местное время пользователя
        local = self.local_now(uid, now)
        #получаем местную дату для записи в бд
        day = local.date().isoformat()
        #находим дату понедельника для недельной статистики
        week = monday(local.date()).isoformat()

        #время завершения
        finished_at = now or datetime.now(timezone.utc)
        #айди конкретной трени
        workout_id = workout["id"]
        #UPDATE записывает итоговые данные только если треня еще не закрыта
        sql = """
            UPDATE workouts
            SET finished_at=?, wellbeing=?, note=?, local_day=?, week_start=?
            WHERE id=? AND finished_at IS NULL
        """
        params = (
            finished_at.isoformat(),
            wellbeing,
            #берем максимум первые 500 символов заметки
            note[:500],
            day,
            week,
            workout_id,
        )

        #все изменения внутри блока сохраняются вместе или отменяются вместе
        with self.transaction():
            #выполняем обновление записи
            closed = self.db.execute(sql, params)
            #rowcount это колво измененных строк, 0 значит ничего не обновили
            if not closed.rowcount:
                raise ValueError("Тренировка уже завершена")
            #возвращаем сколько всего тренек чел закончил
            return self.completed_count(uid)

    #удаляем незаконченные трени без подходов
    def cancel_empty(self, uid):
        #with сам сохраняет изменения
        with self.db:
            self.db.execute(
                #NOT EXISTS проверяет что у этой трени нет ни одного подхода
                """DELETE FROM workouts WHERE user_id=? AND finished_at IS NULL
                AND NOT EXISTS (SELECT 1 FROM sets WHERE workout_id=workouts.id)""",
                (uid,),
            )

    #собираем статистику за 8 недель
    def weekly_stats(self, uid, today=None):
        #берем понедельник текущей недели
        current = monday(today or self.local_now(uid).date())
        rows = []
        #идем от самой старой недели к текущей
        #range идет 7 6 5 4 3 2 1 0, всего восемь недель
        for offset in range(7, -1, -1):
            week = (current - timedelta(weeks=offset)).isoformat()
            #тоннаж это сумма вес*повторы
            volume = self.one(
                #JOIN связывает подходы с тренями по их айди
                """SELECT COALESCE(SUM(s.weight*s.reps),0) AS volume FROM sets s
                JOIN workouts w ON w.id=s.workout_id WHERE w.user_id=? AND w.week_start=? AND w.finished_at IS NOT NULL""",
                (uid, week),
            )["volume"]
            #среднее самочувствие и колво тренек
            #AVG считает среднюю оценку, COUNT кол-во тренек
            health = self.one(
                """SELECT AVG(wellbeing) AS wellbeing,COUNT(*) AS count FROM workouts
                WHERE user_id=? AND week_start=? AND finished_at IS NOT NULL""",
                (uid, week),
            )
            #собираем данные недели в словарь
            row = {"week": week, "volume": volume}
            #добавляем в словарь среднее самочувствие и колво тренек
            row.update(health)
            #добавляем неделю в общий список для графика
            rows.append(row)
        return rows

    #напомнить о трене
    def due_reminders(self, now):
        result = []
        #берем только тех у кого напоминания включены
        for row in self.all("SELECT id FROM users WHERE reminders=1"):
            #достаем айди текущего чела
            uid = row["id"]
            user = self.user(uid)
            #переводим время в часовой пояс этого чела
            local = self.local_now(uid, now)
            #местная дата нужна чтобы не напоминать дважды за день
            day = local.date().isoformat()

            #сначала чекаем день недели и время
            #если сегодня не день трени переходим к следующему типу
            if local.weekday() not in user["weekdays"]:
                continue
            #если рано или поздно тоже пропускаем
            if not in_reminder_window(local, user["reminder_time"]):
                continue

            #не напоминаем если чел сегодня уже потренил
            done = self.one("SELECT id FROM workouts WHERE user_id=? AND local_day=? AND finished_at IS NOT NULL", (uid, day))
            if done:
                continue
            #чекаем не тренит ли чел прямо сейчас
            active = self.active(uid)
            if active:
                #переводим сохраненную строку с датой обратно в datetime
                started = datetime.fromisoformat(active["started_at"])
                #если активная треня началась сегодня пропускаем напоминание
                if started.astimezone(ZoneInfo(user["timezone"])).date() == local.date():
                    continue

            #если чел неделю не тренил отправляем другое уведомление
            #MAX достает время последней законченной трени
            last = self.one("SELECT MAX(finished_at) AS last FROM workouts WHERE user_id=?", (uid,))["last"]
            #если тренек еще не было отсчитываем от даты регистрации
            last = datetime.fromisoformat(last or user["created_at"])
            #напоминание увед просто
            kind = "reminder"
            #сравниваем время в UTC, days это кол-во полных дней без тренек
            if (now.astimezone(timezone.utc) - last.astimezone(timezone.utc)).days >= 7:
                #если прошла неделя ставим другой тип уведа
                kind = "absent"

            #не отправляем одно и то же уведомление два раза
            #SELECT 1 нужен просто чтобы узнать существует ли такая запись
            delivered = self.one("SELECT 1 FROM deliveries WHERE user_id=? AND local_day=? AND kind=?", (uid, day, kind))
            #если такой тип уведа сегодня еще не отправляли добавляем в список
            if not delivered:
                #возвращаем айди, день и тип для кода который отправляет сообщения
                result.append((uid, day, kind))
        return result

    #запоминаем что уведомление уже отправили
    def mark_delivery(self, uid, day, kind):
        #with сам сохраняет изменения
        with self.db:
            #IGNORE не дает ошибку при повторной записи того же уведомления
            self.db.execute("INSERT OR IGNORE INTO deliveries VALUES(?,?,?)", (uid, day, kind))

    #удаляем акк чела
    def delete_user(self, uid):
        #with сам сохраняет изменения
        with self.db:
            #удаляем чела по айди, связанные записи удалятся через CASCADE
            self.db.execute("DELETE FROM users WHERE id=?", (uid,))

    #достаем сохраненные советы
    def saved_tips(self, uid):
        #берем айди сохраненных советов, сортируем по айди
        rows = self.all("SELECT tip_id FROM saved_tips WHERE user_id=? ORDER BY tip_id", (uid,))
        tips = []
        for row in rows:
            #из каждой строки берем нужное поле
            tips.append(row["tip_id"])
        return tips

    #сохраняем или убираем совет
    def set_tip_saved(self, uid, tip_id, saved):
        #with сам сохраняет изменения
        with self.db:
            #saved True значит сохраняем, False значит убираем из избранного
            if saved:
                #если совет уже сохранен второй раз не записываем
                self.db.execute("INSERT OR IGNORE INTO saved_tips VALUES(?, ?)", (uid, tip_id))
            else:
                #удаляем только конкретный совет конкретного чела
                self.db.execute("DELETE FROM saved_tips WHERE user_id=? AND tip_id=?", (uid, tip_id))

    #история конкретного упражнения
    def exercise_history(self, user_id, exercise_id):
        #считаем всю стату по каждой законченной трене
        return self.all(
            #GROUP BY объединяет подходы одной трени, ORDER BY сортирует от старых к новым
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

    #итоги трени и сравнение с прошлой
    def workout_summary(self, uid, workout_id=None):
        #если айди не передали берем последнюю треню
        #если конкретную не указали берем последнюю законченную
        if workout_id is None:
            #DESC сортирует от новых к старым, LIMIT 1 берет одну запись
            workout = self.one(
                """SELECT * FROM workouts WHERE user_id=? AND finished_at IS NOT NULL
                ORDER BY julianday(finished_at) DESC, id DESC LIMIT 1""",
                (uid,),
            )
        else:
            #если айди передали ищем эту треню именно у этого чела
            workout = self.one(
                "SELECT * FROM workouts WHERE user_id=? AND id=? AND finished_at IS NOT NULL",
                (uid, workout_id),
            )
        #если законченной трени нет возвращаем None
        if workout is None:
            return None

        #группируем подходы по упражнениям и считаем итоги каждого
        exercises = self.all(
            """SELECT exercise, COUNT(*) AS sets, SUM(reps) AS reps,
            SUM(weight * reps) AS volume, MAX(epley) AS best_1rm
            FROM sets WHERE workout_id=? GROUP BY exercise ORDER BY MIN(id)""",
            (workout["id"],),
        )
        #сравниваем каждое упражнение с прошлым разом
        for exercise in exercises:
            #если есть вес сравниваем тоннаж иначе повторы
            if exercise["volume"] > 0:
                metric = "volume"
            else:
                metric = "reps"
            #ищем последнюю более раннюю законченную треню с таким же упражнением
            previous = self.one(
                #julianday нужен для сравнения дат, айди решает порядок при одинаковом времени
                """SELECT w.local_day AS day, COUNT(*) AS sets, SUM(s.reps) AS reps, SUM(s.weight * s.reps) AS volume
                FROM sets s JOIN workouts w ON w.id=s.workout_id
                WHERE w.user_id=? AND s.exercise=? AND w.finished_at IS NOT NULL
                  AND (julianday(w.finished_at), w.id) < (julianday(?), ?)
                GROUP BY w.id ORDER BY julianday(w.finished_at) DESC, w.id DESC LIMIT 1""",
                (uid, exercise["exercise"], workout["finished_at"], workout["id"]),
            )
            #не сравниваем подходы с весом и без веса
            #если в одном случае был вес а в другом нет сравнение будет некорректным
            if previous and (previous["volume"] > 0) != (exercise["volume"] > 0):
                previous = None
            #запоминаем что сравниваем: тоннаж или повторы
            exercise["metric"] = metric
            #добавляем прошлые результаты в словарь упражнения
            exercise["previous"] = previous
            #по дефолту изменения неизвестны если прошлой трени нет
            exercise["change"] = None
            #если есть с чем сравнивать считаем разницу
            if previous:
                exercise["change"] = round(exercise[metric] - previous[metric], 2)

        #возвращаем итоги всей трени для отображения в боте
        return {
            "id": workout["id"],
            "day": workout["local_day"],
            "wellbeing": workout["wellbeing"],
            "exercises": exercises,
        }
