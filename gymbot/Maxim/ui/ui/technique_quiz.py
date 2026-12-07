import secrets
from html import escape

from gymbot.gleb.core.technique_quiz import new_round, record_answer

from .common import Flow, home_button, keyboard, screen


async def show_question(content, message, state, round_data):
    key = round_data["questions"][round_data["position"]]
    question = content.technique_quiz[key]
    token = secrets.token_hex(8)
    await state.set_state(Flow.technique_question)
    await state.set_data({"technique_round": round_data, "technique_token": token})
    rows = [[(option, f"skill:answer:{token}:{index}")] for index, option in enumerate(question["options"])]
    await message.answer(
        screen(
            "🧠 Проверь технику",
            f"<i>Вопрос {round_data['position'] + 1} из {len(round_data['questions'])}</i>",
            f"<b>{escape(question['question'])}</b>",
            "Выбери один ответ 👇",
        ),
        reply_markup=keyboard(rows + [home_button()]),
    )


async def quiz_action(store, content, message, uid, state, action):
    if action == "skill:menu":
        await state.clear()
        await message.answer(
            screen(
                "🧠 Проверь технику",
                "Пять вопросов по справочнику упражнений бота.",
                "Выбирай ответ и сразу читай объяснение. В конце увидишь свой результат.",
                "<i>Очки викторины не меняют силовой ранг.</i>",
            ),
            reply_markup=keyboard([[("▶ Начать викторину", "skill:begin")], home_button()]),
        )
        return
    if action == "skill:begin":
        await show_question(content, message, state, new_round(content.technique_quiz))
        return
    parts = action.split(":")
    current, data = await state.get_state(), await state.get_data()
    if len(parts) < 3 or parts[2] != data.get("technique_token"):
        raise ValueError("Этот вопрос уже закрыт. Продолжи по последней кнопке или начни викторину заново.")
    if parts[1] == "answer" and len(parts) == 4 and current == Flow.technique_question.state:
        round_data = data["technique_round"]
        key = round_data["questions"][round_data["position"]]
        question = content.technique_quiz[key]
        updated, correct = record_answer(round_data, content.technique_quiz, int(parts[3]))
        token = secrets.token_hex(8)
        await state.set_state(Flow.technique_feedback)
        await state.set_data({"technique_round": updated, "technique_token": token})
        last = updated["position"] == len(updated["questions"])
        await message.answer(
            screen(
                "✅ Верно!" if correct else "💡 Разберём ответ",
                "Правильный ответ: <b>" + escape(question["options"][question["correct"]]) + "</b>",
                escape(question["explanation"]),
                f"Правильных ответов: <b>{updated['score']}/{updated['position']}</b>",
            ),
            reply_markup=keyboard(
                [
                    [("🏁 Посмотреть итог" if last else "Следующий вопрос →", f"skill:next:{token}")],
                    home_button(),
                ]
            ),
        )
    elif parts[1] == "next" and len(parts) == 3 and current == Flow.technique_feedback.state:
        round_data = data["technique_round"]
        if round_data["position"] < len(round_data["questions"]):
            await show_question(content, message, state, round_data)
            return
        await state.clear()
        review = list(dict.fromkeys(content.technique_quiz[key]["exercise"] for key in round_data["missed"]))
        rows = [[("Повторить: " + content.exercises[key]["name"], "exercise:" + key)] for key in review]
        rows += [[("🔄 Ещё раунд", "skill:begin")], home_button()]
        await message.answer(
            screen(
                "🏁 Викторина завершена",
                f"Твой результат: <b>{round_data['score']}/{len(round_data['questions'])}</b>",
                "Отлично! Все ответы верны."
                if not review
                else "Ниже — упражнения, которые полезно повторить. В карточках есть инструкции и видео.",
            ),
            reply_markup=keyboard(rows),
        )
    else:
        raise ValueError("Шаг уже закрыт. Используй последнюю кнопку викторины.")
