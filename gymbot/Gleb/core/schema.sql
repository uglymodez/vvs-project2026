CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, coach TEXT NOT NULL,
    sex TEXT NOT NULL, experience TEXT NOT NULL, location TEXT NOT NULL,
    days INTEGER NOT NULL CHECK(days BETWEEN 1 AND 7), goal TEXT NOT NULL,
    weight REAL NOT NULL CHECK(weight BETWEEN 25 AND 350),
    height REAL NOT NULL CHECK(height BETWEEN 100 AND 250),
    pain TEXT NOT NULL DEFAULT '[]', pain_since TEXT,
    timezone TEXT NOT NULL DEFAULT 'Europe/Moscow', weekdays TEXT NOT NULL,
    reminder_time TEXT NOT NULL DEFAULT '18:00', reminders INTEGER NOT NULL DEFAULT 1,
    points INTEGER NOT NULL DEFAULT 0, freezes INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS workouts (
    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    program TEXT NOT NULL, location TEXT, started_at TEXT NOT NULL, finished_at TEXT,
    local_day TEXT NOT NULL, week_start TEXT NOT NULL,
    wellbeing INTEGER CHECK(wellbeing BETWEEN 1 AND 5), note TEXT NOT NULL DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS one_active_workout ON workouts(user_id) WHERE finished_at IS NULL;
CREATE TABLE IF NOT EXISTS sets (
    id INTEGER PRIMARY KEY, workout_id INTEGER NOT NULL REFERENCES workouts(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    exercise TEXT NOT NULL, muscle_group TEXT NOT NULL, weight REAL NOT NULL,
    reps INTEGER NOT NULL, epley REAL, brzycki REAL, body_weight REAL NOT NULL,
    submission_key TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS sets_user ON sets(user_id, exercise);
CREATE TABLE IF NOT EXISTS achievements (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    key TEXT NOT NULL, earned_at TEXT NOT NULL, PRIMARY KEY(user_id, key)
);
CREATE TABLE IF NOT EXISTS weeks (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    week_start TEXT NOT NULL, target INTEGER NOT NULL, freeze_used INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(user_id, week_start)
);
CREATE TABLE IF NOT EXISTS deliveries (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    local_day TEXT NOT NULL, kind TEXT NOT NULL,
    PRIMARY KEY(user_id, local_day, kind)
);

CREATE TABLE IF NOT EXISTS plan_exercises (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    position INTEGER NOT NULL, exercise TEXT NOT NULL,
    sets INTEGER NOT NULL CHECK(sets BETWEEN 1 AND 10),
    reps INTEGER NOT NULL CHECK(reps BETWEEN 1 AND 50),
    PRIMARY KEY(user_id, position)
);
CREATE TABLE IF NOT EXISTS meal_plans (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    diet TEXT NOT NULL, reminder_time TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS friend_invites (
    owner INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    token TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS friends (
    first_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    second_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    PRIMARY KEY(first_id, second_id),
    CHECK(first_id < second_id)
);
CREATE INDEX IF NOT EXISTS friends_by_second ON friends(second_id);

CREATE TABLE IF NOT EXISTS shared_goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_id INTEGER NOT NULL, second_id INTEGER NOT NULL, sender INTEGER NOT NULL,
    week_start TEXT NOT NULL, expires_at TEXT NOT NULL,
    target INTEGER NOT NULL CHECK(target BETWEEN 1 AND 3),
    accepted INTEGER NOT NULL DEFAULT 0 CHECK(accepted IN (0, 1)),
    UNIQUE(first_id, second_id), CHECK(sender IN (first_id, second_id)),
    FOREIGN KEY(first_id, second_id) REFERENCES friends(first_id, second_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS leaderboard_members (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    nickname TEXT NOT NULL, nickname_key TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS leaderboard_singles (
    user_id INTEGER NOT NULL REFERENCES leaderboard_members(user_id) ON DELETE CASCADE,
    exercise TEXT NOT NULL, weight REAL NOT NULL CHECK(weight > 0 AND weight <= 1000),
    PRIMARY KEY (user_id, exercise)
);

CREATE TABLE IF NOT EXISTS saved_tips (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tip_id TEXT NOT NULL,
    PRIMARY KEY (user_id, tip_id)
);

CREATE TABLE IF NOT EXISTS exercise_goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    exercise TEXT NOT NULL,
    weight REAL NOT NULL CHECK(weight BETWEEN 0 AND 1000),
    reps INTEGER NOT NULL CHECK(reps BETWEEN 1 AND 50),
    created_at TEXT NOT NULL,
    achieved_at TEXT,
    achieved_set_id INTEGER REFERENCES sets(id) ON DELETE SET NULL,
    UNIQUE(user_id, exercise)
);
