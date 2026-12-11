# ОРГАНИЗУЕТ ИМПОРТ ОСНОВНЫХ ФУНКЦИЙ, КОНСТАНТ И КЛАССА STORE ИЗ ПАКЕТА CORE
#берем функцию для подбора проги тренировок
from .programs import select_program

#берем класс для работы с бд и функции для работы с датами
from .store import Store, monday, utcnow

#берем группы мышц и функцию расчета макс веса на раз
from .strength import GROUPS, estimate_1rm

#указываем что будет доступно при импорте всех объектов из core через *
__all__ = [
    "Store",
    "GROUPS",
    "estimate_1rm",
    "select_program",
    "monday",
    "utcnow"
]
