"""Небольшой справочник с источниками и личным избранным."""

from html import escape

from .common import home_button, keyboard, screen

TOPICS = {
    "gain": "Набор массы",
    "maintain": "Поддержание",
    "loss": "Снижение веса",
    "athlete": "Советы Арнольда",
}


async def nutrition_action(store, content, message, uid, action):
    parts = action.split(":")
    kind = parts[1]
    saved = set(store.saved_tips(uid))
    if kind == "topics" and len(parts) == 2:
        rows = [[(label, "food:topic:" + key)] for key, label in TOPICS.items()]
        rows += [
            [("⭐ Избранные советы", "food:saved")],
            [("🍽 Выбрать пример меню", "plans:diets")],
            home_button(),
        ]
        await message.answer(
            screen(
                "🥗 Питание",
                "Советы о еде, восстановлении и привычках с ссылками на источники. Выбери тему 👇",
                "<i>Примеры меню не рассчитывают твою потребность в калориях.</i>",
            ),
            reply_markup=keyboard(rows),
        )
        return
    if kind == "saved" and len(parts) == 2:
        tips = {key: tip for key, tip in content.nutrition.items() if key in saved}
        title = "⭐ Избранные советы" if tips else "Пока ничего не сохранено. Открой совет и нажми ⭐."
    elif kind == "topic" and len(parts) == 3 and parts[2] in TOPICS:
        tips = {key: tip for key, tip in content.nutrition.items() if tip["topic"] == parts[2]}
        title = TOPICS[parts[2]]
    elif kind in {"tip", "save", "remove"} and len(parts) == 3 and parts[2] in content.nutrition:
        key = parts[2]
        tip = content.nutrition[key]
        if kind in {"save", "remove"}:
            store.set_tip_saved(uid, key, kind == "save")
            saved = set(store.saved_tips(uid))
        button = (
            ("Убрать из избранного", "food:remove:" + key)
            if key in saved
            else ("⭐ Сохранить", "food:save:" + key)
        )
        source = f'<a href="{escape(tip["source_url"], quote=True)}">{escape(tip["source"])}</a>'
        await message.answer(
            screen(
                "🥗 " + tip["title"],
                escape(tip["text"]),
                "⭐ Сохранено в избранном" if key in saved else "Понравился совет? Сохрани его кнопкой ниже.",
                f"<i>Источник: {source}</i>",
            ),
            reply_markup=keyboard(
                [
                    [button],
                    [("⭐ Избранное", "food:saved")],
                    [("← К теме", "food:topic:" + tip["topic"])],
                    home_button(),
                ]
            ),
        )
        return
    else:
        raise ValueError("Такого совета нет. Открой раздел «Питание» заново.")
    rows = [
        [(("⭐ " if key in saved else "") + tip["title"], "food:tip:" + key)] for key, tip in tips.items()
    ]
    rows += [[("← Все темы", "food:topics")], home_button()]
    await message.answer(
        screen(
            title,
            "Открой совет, чтобы прочитать и сохранить его."
            if tips
            else "Советы доступны в разделе «Все темы».",
        ),
        reply_markup=keyboard(rows),
    )
