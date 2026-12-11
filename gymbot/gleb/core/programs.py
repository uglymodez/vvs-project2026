#ПОДБИРАЕТ ТРЕНИРОВОЧНЫЕ ПРОГРАММЫ И АЛЬТЕРНАТИВНЫЕ УПРАЖНЕНИЯ С УЧЁТОМ МЕСТА ТРЕНИРОВОК И ОГРАНИЧЕНИЙ
import random

#берем функцию проверки упражнения из restrictions (ограничения файл прошлый)
from .restrictions import exercise_available


#подбираем упражнения под человека
def select_program(program, catalog, location, pain):

    selected = []  #подошло
    skipped = []   #пропустили

    #проходимся по программе тренировок
    for slot in program["slots"]:
        #не нашли упражнение
        found = False

        #чекаем возможные замены упражнения
        for key in slot["alternatives"]:
            exercise = catalog[key]

            #если упражнение не подходит идем дальше
            if not exercise_available(exercise, location, pain):
                continue

            #копируем упражнение чтобы не менять сам каталог
            new_exercise = exercise.copy()

            #сколько подходов и повторов нужно сделать
            new_exercise["sets"] = slot["sets"]
            new_exercise["reps"] = slot["reps"]

            #упражнение подошло закидываем в список
            selected.append(new_exercise)

            found = True
            break

        #если вообще ничего не подошло пропускаем группу мышц
        if not found:
            skipped.append(slot["group"])

    return selected, skipped


#подбор трени на сегодня
def choose_today(programs, catalog, location, pain, previous=None):

    candidates = []

    #проходимся по всем программам
    for key, program in programs.items():

        #нам нужны только проги на сегодня
        if not key.startswith("today_"):
            continue

        #проверяем подходит ли программа человеку
        exercises, skipped = select_program(
            program, catalog, location, pain
        )

        #если все упражнения подобрали добавляем прогу
        if exercises and not skipped:
            candidates.append(key)

    #если вообще нет подходящих прог
    if not candidates:
        raise ValueError("С текущими ограничениями нет готового варианта. Открой свой план или настройки.")

    alternatives = []

    #чтобы не давать одну и ту же треню подряд
    for key in candidates:
        if key != previous:
            alternatives.append(key)

    #рандомно выбираем новую треню
    if alternatives:
        return random.choice(alternatives)

    #если других вариантов нет берем из того что есть
    return random.choice(candidates)
