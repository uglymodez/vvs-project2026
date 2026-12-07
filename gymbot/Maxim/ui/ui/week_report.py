from aiogram.types import BufferedInputFile

from gymbot.gleb.core.reports import weekly_report
from gymbot.robert.media.reports import week_card

from .common import home_button, keyboard


async def week_action(store, content, message, uid, action):
    if action not in {"week:current", "week:previous"}:
        raise ValueError("Открой отчёт за текущую или прошлую неделю.")
    report = weekly_report(store, uid, previous=action == "week:previous")
    names = {key: ex["name"] for key, ex in content.exercises.items()}
    caption = (
        "<b>🗓 Моя неделя</b>\n\nУчитываются завершённые занятия дома и в зале. Дни считаются без повторов.\n\n"
        "<b>Как читать сравнение</b>\nПоказаны подходы с максимальным весом в первом и последнем занятии "
        "этой недели с одним упражнением; при равном весе выбирается больше повторов."
    )
    await message.answer_photo(
        BufferedInputFile(week_card(report, names), filename="my-week.png"),
        caption=caption,
        reply_markup=keyboard(
            [[("Эта неделя", "week:current"), ("Прошлая", "week:previous")], home_button()]
        ),
    )
