from abc import ABC, abstractmethod
from datetime import date, datetime, time, timedelta
from typing import Dict, List, Optional, Union

from skd.model import (Room, Badge, Permission, Decision, AccessEvent,
                       Employee, AccessPoint)

Moment = Union[date, datetime]


class AccessRepository(ABC):
    @abstractmethod
    def find_badge(self, id: int) -> Optional[Badge]: ...

    @abstractmethod
    def find_employee(self, id: int) -> Optional[Employee]: ...

    @abstractmethod
    def find_point(self, id: int) -> Optional[AccessPoint]: ...

    @abstractmethod
    def find_permission(self, employee_id: int, room_id: int) -> Optional[Permission]: ...

    @abstractmethod
    def save_permission(self, permission: Permission) -> None: ...

    @abstractmethod
    def delete_permission(self, id: int) -> None: ...

    @abstractmethod
    def save_event(self, event: AccessEvent) -> None: ...

    @abstractmethod
    def find_events(self, start: Moment, end: Moment) -> List[AccessEvent]: ...

    @abstractmethod
    def get_employees(self) -> List[Employee]: ...

    @abstractmethod
    def get_badges(self) -> List[Badge]: ...

    @abstractmethod
    def get_rooms(self) -> List[Room]: ...

    @abstractmethod
    def get_points(self) -> List[AccessPoint]: ...

    @abstractmethod
    def get_permissions(self) -> List[Permission]: ...

    @abstractmethod
    def save_employee(self, employee: Employee) -> None: ...

    @abstractmethod
    def save_badge(self, badge: Badge) -> None: ...


def _to_datetime(value: Moment, end_of_day: bool) -> datetime:
    if isinstance(value, datetime):
        return value
    return datetime.combine(value, time.max if end_of_day else time.min)


class DatabaseRepository(AccessRepository):
    def __init__(self) -> None:
        self._connection = None
        self._employees: Dict[int, Employee] = {}
        self._badges: Dict[int, Badge] = {}
        self._rooms: Dict[int, Room] = {}
        self._points: Dict[int, AccessPoint] = {}
        self._permissions: Dict[int, Permission] = {}
        self._events: Dict[int, AccessEvent] = {}

    @classmethod
    def with_demo_data(cls) -> "DatabaseRepository":
        repo = cls()
        today = date.today()
        for employee in (Employee(342, "Иванов Сергей Александрович", "ИТ-отдел"),
                         Employee(198, "Петрова Елена Владимировна", "Лаборатория 101"),
                         Employee(427, "Сидоров Алексей Михайлович", "Серверная", active=False),
                         Employee(312, "Кузнецова Мария Сергеевна", "Отдел разработки"),
                         Employee(276, "Волков Дмитрий Анатольевич", "Административный отдел"),
                         Employee(519, "Николаев Игорь Викторович", "Отдел логистики")):
            repo._employees[employee.id] = employee
            repo._badges[employee.id] = Badge(employee.id, employee.id, f"П-{employee.id:06d}", active=employee.id != 312)
        for room in (Room(1, "Главный холл", 1), Room(2, "Корпус А, лаборатория 101", 2),
                     Room(3, "Серверная", 3), Room(4, "Корпус Б, этаж 2", 2),
                     Room(5, "Склад", 2)):
            repo._rooms[room.id] = room
        for point in (AccessPoint(1, 1, "Главный вход"), AccessPoint(2, 2, "Дверь лаборатории 101"),
                      AccessPoint(3, 3, "Дверь серверной"), AccessPoint(4, 4, "Вход на этаж Б2"),
                      AccessPoint(5, 5, "Вход на склад")):
            repo._points[point.id] = point
        year_ahead, expired = today + timedelta(days=365), today - timedelta(days=10)
        for employee_id, room_id, until in ((342, 1, year_ahead), (342, 3, year_ahead), (198, 1, year_ahead), (198, 2, year_ahead),
                                            (427, 1, year_ahead), (312, 1, year_ahead), (312, 4, year_ahead),
                                            (276, 1, year_ahead), (276, 5, expired), (519, 1, year_ahead), (519, 5, year_ahead)):
            repo.save_permission(Permission(0, employee_id, room_id, until))
        for hour, minute, badge_id, point_id, decision, reason in (
                (9, 12, 519, 1, Decision.ALLOWED, ""),
                (9, 41, 276, 5, Decision.DENIED, "Срок разрешения истёк"),
                (9, 56, 312, 4, Decision.DENIED, "Пропуск заблокирован"),
                (10, 9, 427, 3, Decision.DENIED, "Сотрудник неактивен"),
                (10, 17, 198, 2, Decision.ALLOWED, ""),
                (10, 24, 342, 1, Decision.ALLOWED, "")):
            repo.save_event(AccessEvent(0, badge_id, point_id, decision,
                                        datetime.combine(today, time(hour, minute)), reason))
        return repo

    def find_badge(self, id):
        return self._badges.get(id)

    def find_employee(self, id):
        return self._employees.get(id)

    def find_point(self, id):
        return self._points.get(id)

    def find_permission(self, employee_id, room_id):
        matching = [permission for permission in self._permissions.values()
                    if permission.employee_id == employee_id and permission.room_id == room_id]
        return max(matching, key=lambda permission: permission.valid_until) if matching else None

    def save_permission(self, permission):
        if permission.id == 0:
            permission.id = max(self._permissions, default=0) + 1
        self._permissions[permission.id] = permission

    def delete_permission(self, id):
        self._permissions.pop(id, None)

    def save_event(self, event):
        if event.id == 0:
            event.id = max(self._events, default=0) + 1
        self._events[event.id] = event

    def find_events(self, start, end):
        lower, upper = _to_datetime(start, False), _to_datetime(end, True)
        return sorted((event for event in self._events.values() if lower <= event.timestamp <= upper),
                      key=lambda event: event.timestamp)

    def get_employees(self):
        return list(self._employees.values())

    def get_badges(self):
        return list(self._badges.values())

    def get_rooms(self):
        return list(self._rooms.values())

    def get_points(self):
        return list(self._points.values())

    def get_permissions(self):
        return list(self._permissions.values())

    def save_employee(self, employee):
        self._employees[employee.id] = employee

    def save_badge(self, badge):
        self._badges[badge.id] = badge
