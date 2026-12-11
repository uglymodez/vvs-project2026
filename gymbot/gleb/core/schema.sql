--СТРУКТУРА БАЗА ДАННЫХ, ОПРЕДЕЛЯЕТ ТАБЛИЦЫ, ПОЛЯ, ТИПЫ ДАННЫХ, ПЕРВИЧНЫЕ И ВНЕШНИЕ КЛЮЧИ, ОГРАНИЧЕНИЯ И СВЯЗИ МЕЖДУ ТАБЛИЦАМИ
--создаем табличку с данными челов
--нот нулл типо обязаткльно должен содержатт значение
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    coach TEXT NOT NULL,
    sex TEXT NOT NULL,
    experience TEXT NOT NULL,
    location TEXT NOT NULL,
    days INTEGER NOT NULL CHECK(days BETWEEN 1 AND 7),
    goal TEXT NOT NULL,

    --вес и рост в допустимых пределах
    --реал тип данных, хранение вещественных чисел
    weight REAL NOT NULL CHECK(weight BETWEEN 25 AND 350),
    height REAL NOT NULL CHECK(height BETWEEN 100 AND 250),

    --ограничения человека по деволту пустые потом ели что добавляются сюда
    pain TEXT NOT NULL DEFAULT '[]',
    --дата появления храним тут
    pain_since TEXT,

    --настройки времени и напоминаний
    --интеджер это целые числа
    timezone TEXT NOT NULL DEFAULT 'Europe/Moscow',
    weekdays TEXT NOT NULL,
    reminder_time TEXT NOT NULL DEFAULT '18:00',
    reminders INTEGER NOT NULL DEFAULT 1,

    --очки человека
    points INTEGER NOT NULL DEFAULT 0,

    --колво заморозок
    freezes INTEGER NOT NULL DEFAULT 1,

    --когда чел зарегался
    created_at TEXT NOT NULL
);


--тут храним трени человека
CREATE TABLE IF NOT EXISTS workouts (
    -- у каждого типа есть свой уникальный ключ и числовой идентификатор
    id INTEGER PRIMARY KEY,

    --привязка трени к конкретному челу
    -- при удалении записи из таблицы удаляются связные с ней записи из других таблиц
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,

    program TEXT NOT NULL,
    --где тренил, у старых записей может быть неизвестно поэтому без нот нулл
    location TEXT,

    --когда начал и закончил треню
    started_at TEXT NOT NULL,
    finished_at TEXT,
    local_day TEXT NOT NULL,
    week_start TEXT NOT NULL,

    --самочувствие от 1 до 5 и заметка
    wellbeing INTEGER CHECK(wellbeing BETWEEN 1 AND 5),
    note TEXT NOT NULL DEFAULT ''
);

--чтобы чел не мог начать две трени одновременно
CREATE UNIQUE INDEX IF NOT EXISTS one_active_workout
--ограничение только на незаконченные трени
ON workouts(user_id) WHERE finished_at IS NULL;


--храним отдельные подходы каждой трени
CREATE TABLE IF NOT EXISTS sets (
    id INTEGER PRIMARY KEY,
    --к какой трене относится подход
    workout_id INTEGER NOT NULL REFERENCES workouts(id) ON DELETE CASCADE,
    --какой чел сделал этот подход
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,

    exercise TEXT NOT NULL,
    muscle_group TEXT NOT NULL,
    weight REAL NOT NULL,
    reps INTEGER NOT NULL,

    --расчетный макс вес на раз по двум формулам
    epley REAL,
    brzycki REAL,

    body_weight REAL NOT NULL,

    --чтобы один подход не записался два раза
    submission_key TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);

--для более быстрого поиска подходов
CREATE INDEX IF NOT EXISTS sets_user
ON sets(user_id, exercise);


--достижения человека
CREATE TABLE IF NOT EXISTS achievements (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    key TEXT NOT NULL,
    --когда чел получил ачивку
    earned_at TEXT NOT NULL,
    PRIMARY KEY(user_id, key)
);


--цели на неделю и заморозка
CREATE TABLE IF NOT EXISTS weeks (
    --айди чела которому принадлежит цель
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    week_start TEXT NOT NULL,
    --сколько тренек чел хочет сделать за неделю
    target INTEGER NOT NULL,
    freeze_used INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(user_id, week_start)
);


--храним уже отправленные уведомления
CREATE TABLE IF NOT EXISTS deliveries (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    local_day TEXT NOT NULL,
    --тип уведа
    kind TEXT NOT NULL,
    PRIMARY KEY(user_id, local_day, kind)
);


--упражнения из личной проги чела
CREATE TABLE IF NOT EXISTS plan_exercises (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    --каким по счету идет упражнение в трене
    position INTEGER NOT NULL,
    --айди упражнения из каталога
    exercise TEXT NOT NULL,

    --допустимое кол-во подходов и повторов
    sets INTEGER NOT NULL CHECK(sets BETWEEN 1 AND 10),
    reps INTEGER NOT NULL CHECK(reps BETWEEN 1 AND 50),
    PRIMARY KEY(user_id, position)
);


--план питания и время напоминания
CREATE TABLE IF NOT EXISTS meal_plans (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    diet TEXT NOT NULL,
    reminder_time TEXT NOT NULL
);


--приглашения в друзья
CREATE TABLE IF NOT EXISTS friend_invites (
    owner INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    token TEXT NOT NULL UNIQUE
);


--храним пары друзей
CREATE TABLE IF NOT EXISTS friends (
    first_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    second_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,

    --чтобы одна пара друзей не записывалась два раза
    PRIMARY KEY(first_id, second_id),
    --меньший айди ставим первым чтобы не было дублей друзей
    CHECK(first_id < second_id)
);

--для быстрого поиска друзей по второму айди
CREATE INDEX IF NOT EXISTS friends_by_second
ON friends(second_id);


--общие цели двух друзей
CREATE TABLE IF NOT EXISTS shared_goals (
    --уникальный айди цели увеличивается автоматом чтобы не повторяться
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    first_id INTEGER NOT NULL,
    second_id INTEGER NOT NULL,

    --кто предложил общую цель
    sender INTEGER NOT NULL,

    --период действия цели
    week_start TEXT NOT NULL,
    expires_at TEXT NOT NULL,

    --сколько раз нужно сходить в зал
    target INTEGER NOT NULL CHECK(target BETWEEN 1 AND 3),

    --0 не приняли 1 приняли
    accepted INTEGER NOT NULL DEFAULT 0 CHECK(accepted IN (0, 1)),

    --ограничение на количество целей у пары друзей
    UNIQUE(first_id, second_id),
    CHECK(sender IN (first_id, second_id)),

    --удаляем общую цель если челы больше не друзья
    FOREIGN KEY(first_id, second_id)
        REFERENCES friends(first_id, second_id) ON DELETE CASCADE
);


--челы которые участвуют в рейтинге
CREATE TABLE IF NOT EXISTS leaderboard_members (
    --айди участника рейтинга, один чел одна запись
    --если чел удаляет акк то из рейтинга тоже вылетает
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    nickname TEXT NOT NULL,

    --чтобы не было одинаковых ников
    nickname_key TEXT NOT NULL UNIQUE
);


--максимальный вес на раз который чел ввел сам
CREATE TABLE IF NOT EXISTS leaderboard_singles (
    user_id INTEGER NOT NULL REFERENCES leaderboard_members(user_id) ON DELETE CASCADE,
    exercise TEXT NOT NULL,
    weight REAL NOT NULL CHECK(weight > 0 AND weight <= 1000),

    --один ручной результат на упражнение
    PRIMARY KEY(user_id, exercise)
);


--сохраненные советы человека
CREATE TABLE IF NOT EXISTS saved_tips (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tip_id TEXT NOT NULL,
    PRIMARY KEY(user_id, tip_id)
);


--личные цели по упражнениям
CREATE TABLE IF NOT EXISTS exercise_goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    exercise TEXT NOT NULL,

    --какой вес и сколько повторов хочет сделать чел
    weight REAL NOT NULL CHECK(weight BETWEEN 0 AND 1000),
    reps INTEGER NOT NULL CHECK(reps BETWEEN 1 AND 50),

    --когда поставил и когда выполнил цель
    created_at TEXT NOT NULL,
    achieved_at TEXT,

    --на каком подходе выполнил цель
    achieved_set_id INTEGER REFERENCES sets(id) ON DELETE SET NULL,

    --одна цель на одно упражнение
    UNIQUE(user_id, exercise)
);
