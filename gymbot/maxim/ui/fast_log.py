"""Одно сообщение на подход; последняя кнопка позволяет повторить его."""

import re
import secrets
from html import escape

from gymbot.gleb.core.restrictions import exercise_available

from .common import Flow, home_button, keyboard, numeric, plan, screen


def parse_set(text, uses_weight): # разбираем ввод подхода из строки
    parts = re.split(r"\s*[xх×*]\s*|\s+", text.strip().lower()) # переводим полученное сообщение в формат ["60", "10"]
    if len(parts) == 1 and not uses_weight: # случай если работаем с собственным весом просто вводим число повторений
        parts = ["0", parts[0]]

    if len(parts) != 2 or not parts[1].isdigit(): # следим за форматом ввода, чтобы оба числа были цифрами или числами
        raise ValueError(
            "Пришли вес и повторы: 60 10 или 60×10. Без внешнего веса — только повторы, например 15."
        )

    weight = parts[0]
    reps = parts[1]

    if uses_weight: # если упражнение с доп. весом мин допустимая граница - 5 кг
        min_weight = 5
    else:
        min_weight = 0

    weight = numeric(weight, min_weight, 1000)
    reps = int(reps)
    if not 1 <= reps <= 50 or (not uses_weight and weight != 0):
        raise ValueError("Повторы — целое число от 1 до 50. Для упражнения без веса укажи только повторы.")
    return weight, reps


async def fast_action(store, content, message, uid, state, action):# открываем возможность записи упражнения
    if action.startswith("repeat:"):
        data = await state.get_data() # получаем последние данные из диалога
        current = await state.get_state()
        expected_action = "repeat:" + data.get("token", "")
        if current != Flow.quick_set.state or action != expected_action:
            raise ValueError("Используй последнюю кнопку «Повторить».")

        if data.get("last_reps") is None:
            raise ValueError("Сначала введи первый подход.")
        await save_fast(store, content, message, uid, state, data["last_weight"], data["last_reps"])
        return

    key = action.split(":", 1)[1] #
    ex = content.exercises[key]
    user = store.user(uid)
    if not exercise_available(ex, user["location"], user["pain"]): # проверяем доступно ли приложение (3 аргумента должны быть тру)
        raise ValueError("Упражнение недоступно с учётом места и ограничений.")
    workout = store.active(uid) # проверяем есть ли запущенная тренировка

    if not workout:
        workout_plan = plan(store, content, uid)
        program_key = workout_plan[0]
        workout = store.start_workout(uid, program_key) # создаем тренировку в базе
    last = store.one(
        "SELECT weight,reps FROM sets WHERE user_id=? AND exercise=? ORDER BY id DESC LIMIT 1", (uid, key)
    ) # ищем прошлый результат для кнопки повторить

    token = secrets.token_hex(12) # создаем случайный код для кнопки повторить, чтобы бот понимал, актально ли нажатие
    await state.set_state(Flow.quick_set) # бот переходит в режим записи подхода
    await state.set_data( # сохраняем словарь во временных данных диалога, на случай нажатия кнопки повторить
        {
            "exercise": key,
            "workout_id": workout["id"],
            "token": token,
            "last_weight": last["weight"] if last else None,
            "last_reps": last["reps"] if last else None,
        }
    )

    rows = []  # Список рядов клавиатуры

    if last:  # В базе нашёлся прошлый подход по этому упражнению
        last_weight = last["weight"]
        last_reps = last["reps"]

        repeat_label = f"🔁 Повторить {last_weight:g} × {last_reps}"
        repeat_action = "repeat:" + token
        repeat_button = (repeat_label, repeat_action)
        rows.append([repeat_button])  # Кнопка повтора в отдельном ряду

    video_action = "video:" + key
    video_button = ("▶ Техника упражнения", video_action)
    rows.append([video_button])

    back_button = ("← К упражнениям", "nav:train")
    rows.append([back_button])

    home_row = home_button()
    rows.append(home_row)

    title = "⚡ ЗАПИСЬ ПОДХОДА"
    name = escape(ex["name"])
    weight_hint = escape(ex["weight_hint"])

    if ex["uses_weight"]:
        instruction = (
            "Пришли <code>60 10</code> — это 60 кг × 10 повторов. "
            "Сразу сохраню, без дополнительных подтверждений."
        )
    else:
        instruction = "Пришли число повторов, например <code>15</code>. Сразу сохраню."

    text = screen(title, name, instruction, weight_hint)
    markup = keyboard(rows)
    await message.answer(text, reply_markup=markup)


async def fast_input(store, content, message, uid, state, text):# передаем данные с записанного подхода
    data = await state.get_data()
    values = parse_set(text, content.exercises[data["exercise"]]["uses_weight"]) # ищет упражнение в каталоге, сохраняет повторы вес
    weight = values[0]
    reps = values[1]
    await save_fast(
        store, content, message, uid, state, weight, reps, submission_key=f"msg:{uid}:{message.message_id}"
    )


async def save_fast(store, content, message, uid, state, weight, reps, submission_key=None): # записываем тренировку и поход в БД
    data = await state.get_data()
    workout = store.active(uid) # ищем открытую тренировку
    if not workout or workout["id"] != data["workout_id"]:
        raise ValueError("Тренировка уже завершена. Открой новую через /menu.")
    ex = content.exercises[data["exercise"]]# из словаря всех упражнений бота достаем код нужного
    result = store.add_set(uid, ex, weight, reps, submission_key or data["token"]) # записываем подход в БД

    if result["duplicate"]:
        raise ValueError("Подход уже записан. Используй последнюю кнопку.")

    token = secrets.token_hex(12) # новый 24символьный код для кнопки повторить
    await state.update_data(token=token, last_weight=weight, last_reps=reps)# обновляем поля для кнопки повторить

    work = workout["id"]
    id = ex["id"]

    sql = "SELECT COUNT(*) AS n FROM sets WHERE workout_id=? AND exercise=?"
    params = (work, id)
    countrow = store.one(sql, params) # получаем число подходов
    count = countrow["n"]

    name = escape(ex["name"])
    details = f"{name}\n"
    details += f"{weight:g} кг × {reps} · подход №{count}"

    epley = result["epley"]
    if epley is not None: # если нельзя сделать оценку максимального веса по бржиски делаем по другой формуле
        brzycki = result["brzycki"]

        user = store.user(uid)
        body_weight = user["weight"]
        relative_strength = epley / body_weight

        details += f"\nРасчётный 1RM: {epley:.1f} кг"
        details += f" · Бржицки: {brzycki:.1f} кг"
        details += f"\nОтносительная сила: {relative_strength:.2f} веса тела"

        if result["pr"]: # если новый рекорд выкидываем фразу
            record = content.say("pr")
            details += "\n" + record

    chill_time = ex["rest_seconds"] # расчитываем время отдыха
    details += f"\nОтдых: {chill_time} секунд."

    if result["reached_goal"]: # если личная цель выполнена, поздравляем
        details += "\n🎯 Личная цель выполнена!"

    repeat = f"🔁 Повторить {weight:g} × {reps}"
    repeat_action = "repeat:" + token
    repeat_button = (repeat, repeat_action)

    exercises_button = ("🏋️ Другое упражнение", "nav:train")
    finish_button = ("✅ Завершить тренировку", "finish")

    rows = [
        [repeat_button],
        [exercises_button],
        [finish_button],
    ]

    title = "✅ ПОДХОД ЗАПИСАН"
    instruction = "Отправь следующий подход сообщением или нажми «Повторить»."
    text = screen(title, details, instruction)
    markup = keyboard(rows)

    await message.answer(text, reply_markup=markup)
