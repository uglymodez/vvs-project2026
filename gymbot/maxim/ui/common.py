from __future__ import annotations

import math
from html import escape

from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from gymbot.gleb.core import select_program

WEEKDAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]

# функция форматирования текста
def screen(title, *blocks): # *blocks - собирааем все строки после title в кортеж
    safe_title = title
    parts = [safe_title]

    for i in blocks:
        if not i:
            continue

        clean_block = i.strip()
        parts.append(clean_block)

    text = "\n\n".join(parts)
    return text

#Группа состояний потока aiogram
class Flow(StatesGroup):
    onboarding = State() # анкета
    pain = State() # отмечаем зоны боли
    quick_set = State() # ожидание веса и повторов
    setting = State() # меняем настройки
    today = State() # случайная тренировка
    exercise_goal = State() # данные личной цели
    leaderboard_nick = State() # ник для рейтинга
    leaderboard_weight = State() # вес для рейтинга
    leaderboard_confirm = State() # подтверждаем результат


def keyboard(rows): #  из полученных рядов, создаем кнопки
    knopki = []

    for row in rows:
        imena = []

        for text, data in row: # читаем что в каждом элементе списка и смотрим на эти поля
            button = InlineKeyboardButton(text=text, callback_data=data) # callback_data - что возвращаем при нажатии на кнопку
            imena.append(button)

        knopki.append(imena)

    markup = InlineKeyboardMarkup(inline_keyboard=knopki)
    return markup


def home_button(): # функция быстрого добавления кнопки меню
    button = ("← Меню", "nav:menu")
    row = [button]
    return row

def numeric(text, low, high): # функция для приведения данных к необходимому виду
    try:
        value = float(text.strip().replace(",", "."))
    except (ValueError, AttributeError):
        raise ValueError(f"Введи число от {low} до {high}.") from None
    if not (low <= value <= high):
        raise ValueError(f"Нужно число от {low} до {high}.")
    return value


POINTS_PER_WORKOUT = 10
POINTS_PER_RANK = 100


def rank_text(completed): # просто считаем количество тренировок и систему рангов
    points = completed * POINTS_PER_WORKOUT
    return f"⭐ Ранг {1 + points // POINTS_PER_RANK} · {points} очков"


def plan(store, content, uid, program_key=None): #из кода переданнйо программы или тренировки с учетом ограничений выдает, что делать
    user = store.user(uid)
    active = store.active(uid)

    key = program_key
    if active and not key: # если тренировка активна и у нее нет кода
        key = active["program"]

    if key not in content.programs: # если тренировка неактивна и нет ключа чередуем тренировки с ключами А и В по очереди
        completed = store.completed_count(uid)
        if completed % 2 == 0:
            key = "A"
        else:
            key = "B"

    basa = content.programs[key]
    program = content.adapt(basa, user) # подстраиваем программу по выбранному коду .adapt() у Роберта, метод в зависимости от уровня нагрузки подстраивает программу

    catalog = content.exercises
    mesto = user["location"]
    pain = set(user["pain"]) # превращаем список в омножество ( для удобства проверки)

    prog_tren = select_program(program, catalog, mesto, pain) # подбирает упражнения
    exercises = prog_tren[0]
    skipped = prog_tren[1]

    return key, program, exercises, skipped
