"""Фильтр каталога упражнений, без диагноза и назначения лечебной нагрузки."""

INDIVIDUAL_PLAN_REASONS = {"heart", "breathing", "abdomen", "medical"}
INDIVIDUAL_PLAN_NOTICE = (
    "Для отмеченных медицинских ограничений бот не подбирает нагрузку автоматически. "
    "Согласуй упражнения и интенсивность с врачом или специалистом, который знает твои ограничения. "
    "Дневник и остальные разделы остаются доступны."
)


def requires_individual_plan(pain):
    return bool(set(pain).intersection(INDIVIDUAL_PLAN_REASONS))


def exercise_available(exercise, location, pain):
    return (
        not requires_individual_plan(pain)
        and location in exercise["locations"]
        and not set(pain).intersection(exercise["loads"])
    )
