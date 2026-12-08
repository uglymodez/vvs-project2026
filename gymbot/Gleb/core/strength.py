import math

GROUPS = ("chest", "back", "legs", "shoulders", "arms")
RANKS = ("Новичок", "Бронза", "Серебро", "Золото", "Платина", "Алмаз")


def estimate_1rm(weight: float, reps: int, formula: str = "epley") -> float:
    if not math.isfinite(weight) or not 0 < weight <= 1000:
        raise ValueError("Вес должен быть от 0 до 1000 кг (не включая 0)")
    if type(reps) is not int or not 1 <= reps <= 12:
        raise ValueError("Для оценки 1RM нужно от 1 до 12 повторений")
    if formula not in {"epley", "brzycki"}:
        raise ValueError("Неизвестная формула")
    if reps == 1:
        return weight
    if formula == "epley":
        return weight * (1 + reps / 30)
    return weight * 36 / (37 - reps)


def rank_for(ratio: float, thresholds: list[float]) -> int:
    if len(thresholds) != 5 or thresholds != sorted(set(thresholds)):
        raise ValueError("Нужны 5 возрастающих порогов")
    rank = 0
    for threshold in thresholds:
        if ratio >= threshold:
            rank += 1
    return rank
