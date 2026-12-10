"""Read-only JSON content; the core never imports this module."""

import json
from html import escape
from pathlib import Path

from gymbot.gleb.core import GROUPS

ROOT = Path(__file__).resolve().parent / "catalog"
VIDEO_DIR = ROOT.with_name("videos")
GROUP_NAMES = dict(zip(GROUPS, ["Грудь", "Спина", "Ноги", "Плечи", "Руки"]))
PAIN_NAMES = {
    "neck": "Шея",
    "shoulder": "Плечи",
    "elbow": "Локти",
    "wrist": "Запястья / кисти",
    "upper_back": "Верх спины",
    "lower_back": "Поясница",
    "hip": "Таз / бедро",
    "knee": "Колени",
    "ankle": "Голеностоп / стопы",
    "heart": "Сердце / давление",
    "breathing": "Дыхание / лёгкие",
    "abdomen": "Живот / пах",
    "medical": "Другое / после операции",
}
EXPERIENCE_NAMES = {"new": "🟢 Начальный", "some": "🟡 Средний", "advanced": "🔴 Высокий"}


WORKOUT_UNITS = {"volume": "кг·повт.", "reps": "повт."}


class Content:
    def __init__(self, root: Path = ROOT):
        for name in (
            "exercises",
            "programs",
            "adaptation",
            "nutrition",
            "messages",
            "guides",
            "authors",
            "channels",
        ):
            setattr(self, name, json.loads((root / f"{name}.json").read_text(encoding="utf-8")))
        self.validate()

    def validate(self):
        for key, exercise in self.exercises.items():
            assert exercise["id"] == key and exercise["group"] in GROUPS
            assert set(exercise["loads"]) <= PAIN_NAMES.keys()
            assert isinstance(exercise["uses_weight"], bool)
            assert exercise["steps"] and exercise["mistakes"] and exercise["checklist"]
        for program in self.programs.values():
            for slot in program["slots"]:
                assert all(key in self.exercises for key in slot["alternatives"])
        for guide in self.guides.values():
            assert guide["title"] and guide["intro"] and guide["sections"] and guide["sources"]
        assert isinstance(self.authors["text"], str)
        for tip in self.nutrition.values():
            assert tip["topic"] == "athlete"
            assert tip["title"] and tip["text"] and tip["source_url"].startswith("https://")

    def say(self, key: str, **values) -> str:
        return self.messages[key].format(**values)

    def adapt(self, program: dict, user: dict) -> dict:
        slots = []
        for slot in program["slots"]:
            adjusted = slot.copy()
            adjusted["sets"] = self.adaptation["experience_sets"][
                program.get("load_level", user["experience"])
            ]
            adjusted["reps"] = self.adaptation["goal_reps"][user["goal"]]
            slots.append(adjusted)
        return {**program, "slots": slots}

    def exercise_text(self, key: str) -> str:
        ex = self.exercises[key]
        sections = [
            f"<b>🏋️ {escape(ex['name'])}</b>",
            "Группа мышц: <b>" + GROUP_NAMES[ex["group"]] + "</b>\n" + escape(ex["weight_hint"]),
            "<b>▶️ Как выполнять</b>\n"
            + "\n".join(f"{i}. {escape(step)}" for i, step in enumerate(ex["steps"], 1)),
            "<b>⚠️ Частые ошибки</b>\n" + "\n".join("• " + escape(x) for x in ex["mistakes"]),
            "<b>✅ Самопроверка</b>\n" + "\n".join("• " + escape(x) for x in ex["checklist"]),
            "<b>🌱 Вариант проще</b>\n" + escape(ex["easier"]),
            "<i>При боли остановись. Инструкция не заменяет очную проверку техники.</i>",
        ]
        return "\n\n".join(sections)
