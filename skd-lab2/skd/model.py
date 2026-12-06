"""Классы данных («data»). Методов нет — только атрибуты (см. базовую диаграмму классов)."""
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum


class Решение(Enum):
    РАЗРЕШЕНО = "РАЗРЕШЕНО"
    ОТКАЗ = "ОТКАЗ"


@dataclass
class Сотрудник:
    код: int
    ФИО: str
    подразделение: str
    активен: bool = True


@dataclass
class Пропуск:
    код: int
    кодСотрудника: int
    номерКарты: str
    активен: bool = True


@dataclass
class Помещение:
    код: int
    название: str
    уровеньБезопасности: int


@dataclass
class ТочкаДоступа:
    код: int
    кодПомещения: int
    название: str


@dataclass
class Разрешение:
    код: int
    кодСотрудника: int
    кодПомещения: int
    действуетДо: date


@dataclass
class СобытиеДоступа:
    код: int
    кодПропуска: int
    кодТочки: int
    результат: Решение
    время: datetime
    причинаОтказа: str = ""
