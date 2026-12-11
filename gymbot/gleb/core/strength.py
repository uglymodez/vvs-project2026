#РАССЧИТЫВАЕТ ПРЕДПОЛАГАЕМЫЙ МАКСИМАЛЬНЫЙ ВЕС НА ОДНО ПОВТОРЕНИЕ ПО ФОРМУЛАМ, ПРОВЕРЯЕТ КОРРЕКТНОСТЬ ВХОДНЫХ ДАННЫХ
import math

# чекаем группы мышц
GROUPS = ("chest", "back", "legs", "shoulders", "arms")


#расчет 1рм
def estimate_1rm(weight, reps, formula="epley"):

    #корректность числа проверка
    if not math.isfinite(weight):
        raise ValueError("Некорректный вес")

    #нормальный ли вводит вес
    if weight <= 0 or weight > 1000:
        raise ValueError("Недопустимый вес")

    #число повторений целое
    if type(reps) != int:
        raise ValueError("Введите целое число")

    #допустимое число повторений
    if reps < 1 or reps > 12:
        raise ValueError("Введите от 1 до 12 повторений")

    if formula != "epley" and formula != "brzycki":
        raise ValueError("Неизвестная формула")

    #один повтор - 1рм уже есть типо макс вес
    if reps == 1:
        return weight

    #Эпли
    if formula == "epley":
        return weight * (1 + reps / 30)

    #Бжицки
    return weight * 36 / (37 - reps)
