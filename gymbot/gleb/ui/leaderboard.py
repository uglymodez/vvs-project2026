import re
import secrets
from html import escape

from gymbot.gleb.core import leaderboard
from gymbot.maxim.ui.common import Flow, home_button, keyboard, screen


def parse_single(text, exercise):
    text = text.strip().lower().replace(",", ".")
    if exercise == "bench":
        text = re.sub(r"^(?:(?:мой )?жим(?: л[её]жа)?(?: на раз)?|жму)\s*[:—-]?\s+", "", text)
    match = re.fullmatch(r"([0-9]{1,4}(?:\.[0-9]{1,2})?)\s*(?:кг|kg)?(?:\s*(?:[xх×]\s*1|на раз))?", text)
    if not match or not 0 < float(match[1]) <= 1000:
        raise ValueError("Введи вес одного повтора в кг, например 140 или 82,5 кг (от 0,01 до 1000).")
    return float(match[1])


async def show_board(store, content, message, uid, key=""):
    participant = leaderboard.member(store, uid)
    rows = []
    if key:
        exercise = content.exercises[key]
        lines = [f"<b>🏆 {escape(exercise['name'])} · топ-5</b>\n", exercise["weight_hint"], ""]
        results = leaderboard.top_five(store, key)
        for place, result in enumerate(results, 1):
            if result["manual"]:
                source = "на 1 раз, указан вручную"
            elif result["reps"] == 1:
                source = "1 повтор из дневника"
            else:
                source = f"расчёт по {result['weight']:g} кг × {result['reps']}"
            medal = ("🥇", "🥈", "🥉")[place - 1] if place <= 3 else f"{place}."
            lines.append(
                f"{medal} {escape(result['nickname'])} — <b>{result['score']:g} кг</b>\n<i>{source}</i>\n"
            )
        if not results:
            lines.append("Пока никто не добавил результат.")
        if participant:
            own = leaderboard.single(store, uid, key)
            if own:
                lines.append(f"Твой максимум, указанный вручную: {own['weight']:g} кг.")
            rows.append([("Указать максимум", f"board:enter:{key}")])
        else:
            rows.append([("Участвовать", f"board:join:{key}")])
        rows.append([("← Выбрать другое упражнение", "board:menu")])
    else:
        lines = ["<b>🏆 Лидерборд</b>\n", "Выбери упражнение, чтобы увидеть пять лучших результатов."]
        rows = [[(ex["name"], f"board:view:{k}")] for k, ex in content.exercises.items() if ex["uses_weight"]]
        if participant:
            lines.append(f"\nТвой ник: <b>{escape(participant['nickname'])}</b>")
            rows.append([("Выйти из рейтинга", "board:leave")])
        else:
            rows.append([("Участвовать", "board:join")])
    await message.answer("\n".join(lines), reply_markup=keyboard(rows + [home_button()]))


async def board_action(store, content, message, uid, state, action):
    parts = action.split(":")
    kind = parts[1]
    key = parts[2] if len(parts) == 3 else ""
    if kind in ("save", "exit"):
        data = await state.get_data()
        if await state.get_state() != Flow.leaderboard_confirm.state or action != data.get("confirmation"):
            raise ValueError("Эта кнопка устарела. Открой лидерборд заново.")
        if kind == "exit":
            leaderboard.leave(store, uid)
        else:
            leaderboard.save_single(store, uid, data["exercise"], data["weight"])
        await state.clear()
        await show_board(store, content, message, uid, data.get("exercise", ""))
        return

    if key and not content.exercises.get(key, {}).get("uses_weight"):
        raise ValueError("Выбери упражнение из лидерборда.")
    back = ("← Назад", f"board:view:{key}" if key else "board:menu")
    if kind == "menu" or (kind == "view" and key):
        await state.clear()
        await show_board(store, content, message, uid, key)
    elif kind == "join":
        await state.set_data({"exercise": key})
        await state.set_state(Flow.leaderboard_nick)
        await message.answer(
            screen(
                "✏️ Твой ник в рейтинге",
                "Введи ник для рейтинга.",
                "Под ним все пользователи бота увидят твои лучшие результаты из завершённых тренировок и максимумы, которые ты укажешь вручную.",
                "<i>Выйти можно в меню лидерборда.</i>",
            ),
            reply_markup=keyboard([[back]]),
        )
    elif kind == "enter" and key:
        if not leaderboard.member(store, uid):
            raise ValueError("Сначала выбери «Участвовать» и задай ник.")
        await state.set_data({"exercise": key})
        await state.set_state(Flow.leaderboard_weight)
        ex = content.exercises[key]
        await message.answer(
            screen(
                "💪 Максимум на один повтор",
                f"<b>{escape(ex['name'])}</b>\n{ex['weight_hint']}",
                "Напиши известный вес, например <code>140 кг</code>.\nМожно заменить ранее указанный максимум.",
            ),
            reply_markup=keyboard([[back]]),
        )
    elif kind == "leave":
        confirmation = "board:exit:" + secrets.token_hex(6)
        await state.set_data({"confirmation": confirmation})
        await state.set_state(Flow.leaderboard_confirm)
        await message.answer(
            screen(
                "🚪 Выйти из лидерборда?",
                "Бот скроет результаты и удалит максимумы, введённые вручную.",
                "Тренировки останутся в дневнике.",
            ),
            reply_markup=keyboard([[("Выйти", confirmation)], [back]]),
        )
    else:
        raise ValueError("Кнопка устарела. Открой лидерборд заново.")


async def board_input(store, content, message, uid, state, current, data):
    key = data["exercise"]
    if current == Flow.leaderboard_nick.state:
        leaderboard.join(store, uid, message.text or "")
        await state.clear()
        await show_board(store, content, message, uid, key)
        return
    weight = parse_single(message.text or "", key)
    confirmation = "board:save:" + secrets.token_hex(6)
    await state.update_data(weight=weight, confirmation=confirmation)
    await state.set_state(Flow.leaderboard_confirm)
    await message.answer(
        screen(
            "📝 Проверь максимум",
            escape(content.exercises[key]["name"]),
            f"<b>{weight:g} кг × 1</b>",
            "Указать этот максимум в рейтинге?\n<i>В дневник тренировка не добавится.</i>",
        ),
        reply_markup=keyboard([[("Подтвердить", confirmation)], [("← Назад", f"board:view:{key}")]]),
    )
