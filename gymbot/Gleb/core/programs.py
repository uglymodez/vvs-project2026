import random

from .restrictions import exercise_available


def select_program(
    program: dict, catalog: dict, location: str, pain: set[str]
) -> tuple[list[dict], list[str]]:
    """First available compatible alternative for each slot; no medical inference."""
    selected, skipped = [], []
    for slot in program["slots"]:
        for key in slot["alternatives"]:
            exercise = catalog[key]
            if not exercise_available(exercise, location, pain):
                continue
            selected.append({**exercise, "sets": slot["sets"], "reps": slot["reps"]})
            break
        else:
            skipped.append(slot["group"])
    return selected, skipped


def choose_today(programs, catalog, location, pain, previous=None):
    """Выбрать готовый вариант, для каждого упражнения которого есть замена."""
    candidates = []
    for key, program in programs.items():
        if not key.startswith("today_"):
            continue
        exercises, skipped = select_program(program, catalog, location, pain)
        if exercises and not skipped:
            candidates.append(key)
    if not candidates:
        raise ValueError("С текущими ограничениями нет готового варианта. Открой свой план или настройки.")
    alternatives = [key for key in candidates if key != previous]
    return random.choice(alternatives or candidates)
