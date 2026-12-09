"""Небольшой справочник с источниками и личным избранным."""

from html import escape

from gymbot.maxim.ui.common import home_button, keyboard, screen


async def nutrition_action(store, content, message, uid, action):
    parts = action.split(":")
    kind = parts[1]
    saved = set(store.saved_tips(uid))
    if kind == "topics" and len(parts) == 2:
        await message.answer(
            screen("🥗 Питание", "Открой материалы атлетов или избранные советы."),
            reply_markup=keyboard([
                [("💪 Питание и советы звёзд", "food:topic:athlete")],
                [("⭐ Избранные советы", "food:saved")],
                home_button(),
            ]),
        )
        return
    if kind == "saved" and len(parts) == 2:
        tips = {key: tip for key, tip in content.nutrition.items() if key in saved}
        title = "⭐ Избранные советы" if tips else "Пока ничего не сохранено. Открой совет и нажми ⭐."
    elif kind == "topic" and len(parts) == 3 and parts[2] == "athlete":
        tips = {key: tip for key, tip in content.nutrition.items() if tip["topic"] == parts[2]}
        title = "💪 Питание и советы звёзд"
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
                "<b>Как применить</b>\n" + escape(tip["takeaway"]) if tip.get("takeaway") else "",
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
    rows += [[("← Питание", "food:topics")], home_button()]
    await message.answer(
        screen(
            title,
            "Арнольд, Джефф Ниппард и Хэмптон Лю: конкретные мысли из их материалов. Открой совет и сохрани понравившийся."
            if kind == "topic" and parts[2] == "athlete"
            else "Открой совет, чтобы прочитать и сохранить его."
            if tips
            else "Советы доступны в разделе «Питание».",
        ),
        reply_markup=keyboard(rows),
    )
