class PersonalPlans:
    """Методы Store для работы с таблицами личных тренировок и рациона."""

    def personal_plan(self, uid):
        return self.all(
            "SELECT exercise, sets, reps FROM plan_exercises WHERE user_id=? ORDER BY position", (uid,)
        )

    def save_personal_plan(self, uid, entries):
        if self.active(uid):
            raise ValueError("Сначала заверши текущую тренировку.")
        with self.db:
            self.db.execute("DELETE FROM plan_exercises WHERE user_id=?", (uid,))
            for position, (exercise, sets, reps) in enumerate(entries):
                self.db.execute(
                    "INSERT INTO plan_exercises VALUES(?,?,?,?,?)", (uid, position, exercise, sets, reps)
                )

    def meal_plan(self, uid):
        return self.one("SELECT diet, reminder_time FROM meal_plans WHERE user_id=?", (uid,))

    def save_meal_plan(self, uid, diet, clock):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO meal_plans VALUES(?,?,?)", (uid, diet, clock))

    def clear_meal_plan(self, uid):
        with self.db:
            self.db.execute("DELETE FROM meal_plans WHERE user_id=?", (uid,))
