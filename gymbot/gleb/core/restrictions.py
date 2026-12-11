#ПРОВЕРЯЕТ ДОСТУПНОСТЬ УПРАЖНЕНИЙ С УЧЁТОМ МЕД. ОГРАНИЧЕНИЙ, ПРОБЛЕМНЫХ ЧАСТЕЙ ТЕЛА И МЕСТА ТРЕНИРОВОК
#нагрузка должна корелироваться с ограничениями человека
#медицинские ограничения
INDIVIDUAL_PLAN_REASONS = {"heart", "breathing", "abdomen", "medical"}

# Предупреждение для пользователя
INDIVIDUAL_PLAN_NOTICE = (
    "Для отмеченных медицинских ограничений бот не подбирает нагрузку автоматически. "
    "Согласуй упражнения и интенсивность с врачом или специалистом, который знает твои ограничения. "
)


#проверка медицинские ограничения пользователя
def requires_individual_plan(pain):
    for problem in pain:
        #проверка что ограниженния из мн-ва
        if problem in INDIVIDUAL_PLAN_REASONS:
            return True

    return False


#проверка доступность упражнения
def exercise_available(exercise, location, pain):

    #братишке нужен ли индивидуальный план?
    if requires_individual_plan(pain):
        return False

    #место тренировки подходит или не
    if location not in exercise["locations"]:
        return False

    #проверка нагрузки на проблемные части тела
    for problem in pain:
        if problem in exercise["loads"]:
            return False

    #всё гуд проверки пройдены
    return True
