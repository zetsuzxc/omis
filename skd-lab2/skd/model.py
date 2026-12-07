from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum


class Decision(Enum):
    ALLOWED = "РАЗРЕШЕНО"
    DENIED = "ОТКАЗ"


@dataclass
class Employee:
    id: int
    full_name: str
    department: str
    active: bool = True


@dataclass
class Badge:
    id: int
    employee_id: int
    card_number: str
    active: bool = True


@dataclass
class Room:
    id: int
    name: str
    security_level: int


@dataclass
class AccessPoint:
    id: int
    room_id: int
    name: str


@dataclass
class Permission:
    id: int
    employee_id: int
    room_id: int
    valid_until: date


@dataclass
class AccessEvent:
    id: int
    badge_id: int
    point_id: int
    result: Decision
    timestamp: datetime
    denial_reason: str = ""
