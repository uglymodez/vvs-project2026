from __future__ import annotations

from html import escape

from gymbot.gleb.core import goals
from gymbot.gleb.core.restrictions import INDIVIDUAL_PLAN_NOTICE, requires_individual_plan
from gymbot.gleb.ui.goals import score
from gymbot.robert.content import EXPERIENCE_NAMES, GROUP_NAMES, WORKOUT_UNITS

from .common import POINTS_PER_WORKOUT, home_button, keyboard, plan, rank_text, screen


async def training(store, content, message, uid, state): # показывае план с упражнениями и кнопками
    await state.clear()

    user = store.user(uid)
    active = store.active(uid) # выбираем тренировку
    pain = user["pain"] # смотрим списокограничений
    barba = requires_individual_plan(pain) # true esli est ogranichenya


    if barba:
        rows = []

        if active: # если есть тренировка
            finish_button = ("✅ Завершить занятие", "finish")
            rows.append([finish_button])

        pain = ("🩹 Проверить ограничения", "nav:pain")
        rows.append([pain])
        rows.append(home_button())

        title = "🩹 Нужен индивидуальный подбор"
        text = screen(title, INDIVIDUAL_PLAN_NOTICE)
        markup = keyboard(rows)
        await message.answer(text, reply_markup=markup)
        return

    trenya = plan(store, content, uid)
    program = trenya[1] # данные программы
    exercises = trenya[2] # список упражнений
    skipped = trenya[3] # список группы мышц

    #собираем данные для тренировки

    title = "🏋️ " + program["name"]
    deff = content.say("start")

    experience = user["experience"]
    level = EXPERIENCE_NAMES[experience] # берем уровень чела, указанный при реге
    level_treni = "Уровень нагрузки: " + level

    location = user["location"]
    zal_ili_dom = content.adaptation["equipment"]
    equipment = zal_ili_dom[location]
    equipment_text = "📍 " + equipment #

    exercise_lines = []
    for dvizhenie in exercises:
        name = dvizhenie["name"] # название
        sets = dvizhenie["sets"] # подходы
        reps = dvizhenie["reps"] # повторения
        line = f"• {name} · {sets} × {reps}"
        exercise_lines.append(line)

    exercise_list = "\n".join(exercise_lines) # для удобства и красоты делаем список
    instruction = "Нажми упражнение и пришли вес + повторы одним сообщением."
    plan_text = instruction + "\n\nПлан на занятие\n" + exercise_list
    text = screen(title, deff, level_treni, equipment_text, plan_text) # составляем окончательный план на занятие

    if skipped:# объясняем какие группы мышц мы скипнули
        skip = []
        for group in skipped:
            skip1 = GROUP_NAMES[group]
            skip.append(skip1)

        skipl = ", ".join(skip)
        text += f"\n\n🩹 Нет подходящей замены: {skipl}. Эти группы пропущены."

    warmup_button = ("🤸 Разминка", "warm:guide")
    rows = [[warmup_button]]

    for dvizhenie in exercises:
        label = "📝 " + dvizhenie["name"]
        act = "fast:" + dvizhenie["id"]
        button = (label, act)
        rows.append([button])

    if active: # кнопка завершения, когда тренировка активна
        finish_button = ("✅ Завершить", "finish")
        rows.append([finish_button])

    elif exercises:
        button = ("▶ Начать тренировку", "begin")
        rows.append([button])

    rows.append(home_button())
    markup = keyboard(rows)
    await message.answer(text, reply_markup=markup)


async def finish(store, content, message, uid, state): # закрывает открытую тренировку , считает очки
    active = store.active(uid)
    if not active:
        raise ValueError("Нет активной тренировки.")

    id = active["id"]
    completed = store.finish_workout(uid) # сколько тренировок у человека с учетом законченной
    await state.clear()

    text = content.say("finished") # Тренировка завершена. Резульаты сохранены.
    text += f"\n+{POINTS_PER_WORKOUT} очков\n" # POINTS_PER_WORKOUT = 10
    text += rank_text(completed) # rank_test -> текущий ранг

    obshie = goals.active_for(store, uid)
    if obshie:
        scores = []
        for goal in obshie[:3]: # смотрим ток первые 3, если их больше, чтобы не засорять текст
            scores.append(score(store, goal)) # score - вызывает общий текст о прогрессе

        text += "\n\nСовместные цели\n"
        text += "\n".join(scores)

        if len(obshie) > 3:
            text += "\nОстальные цели — в дневниках друзей."

    summary = store.workout_summary(uid, id)
    intro = (text,) # кладем данные в кортеж
    await summary_screen(store, content, message, uid, summary, intro=intro)


async def summary_screen(store, content, message, uid, summary, intro=()): # подводим итог треировке
    if summary is None:
        text = "Здесь появится итог первой завершённой тренировки."

        training_button = ("🏋️ Тренировка", "nav:train")
        training_row = [training_button]
        back_row = home_button()
        rows = [training_row, back_row]
        markup = keyboard(rows)

        await message.answer(text, reply_markup=markup)
        return

    day = summary["day"]
    results = summary["exercises"]

    sets = 0
    for result in results:
        sets += result["sets"]

    title = f"📋 Итог тренировки · {day}"
    sets_text = f"Подходов: <b>{sets}</b>"

    lines = [title, "", sets_text, ""]
    lines.extend(intro) # intro из finish в нем модержится ранг, цели и т.д.
    lines.append("")
    for result in results:
        key = result["exercise"]
        exercise = content.exercises.get(key)


        name = key
        if exercise:
            name = exercise["name"]

        name = escape(name)
        sets = result["sets"]
        lines.append(f"{name} · {sets} подх.")

        metric = result["metric"] # берем ключ показателя для сравнения
        unit = WORKOUT_UNITS[metric] # единица измерения показателя
        current = int(result[metric])
        previous = result["previous"] # берем данные с предыдущего занятия

        if previous:
            last_day = previous["day"]
            before = int(previous[metric])
            izm = int(result["change"])

            change_text = str(izm)
            if izm > 0:
                change_text = "+" + change_text

            itog = (
                f"прошлый раз ({last_day}) {before} → "
                f"сейчас {current} {unit} ({change_text})"
            )
        else:
            itog = f"сейчас {current} {unit} · пока без сравнения"

        lines.append(itog)

        best_1rm = result["best_1rm"]
        if best_1rm is not None:
            best = int(best_1rm)
            lines.append(f"↗️ Лучший 1RM по Эпли за занятие: {best} кг")

        lines.append("")

    text = "\n".join(lines)
    text = text.strip() # форматируем

    progress_button = ("📈 Прогресс", "nav:progress")
    metrics_button = ("Как считаются показатели?", "nav:metrics")
    back_row = home_button()
    rows = [[progress_button], [metrics_button], back_row]

    markup = keyboard(rows)
    await message.answer(text, reply_markup=markup)
