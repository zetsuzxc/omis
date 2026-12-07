from abc import ABC, abstractmethod
from datetime import date, datetime

from skd.model import Badge, Permission, Decision, AccessEvent
from skd.repository import AccessRepository


class AccessCheck(ABC):
    @abstractmethod
    def check_access(self, badge_id: int, point_id: int) -> Decision: ...


class IdentityCheck(ABC):
    @abstractmethod
    def check(self, badge: Badge) -> bool: ...


class CardCheck(IdentityCheck):
    def check(self, badge: Badge) -> bool:
        return badge.active


class AccessCheckService(AccessCheck):
    def __init__(self, repository: AccessRepository, identity_check: IdentityCheck):
        self._repository = repository
        self._identity_check = identity_check

    def check_access(self, badge_id: int, point_id: int) -> Decision:
        decision, reason = self._decide(badge_id, point_id)
        self._repository.save_event(
            AccessEvent(0, badge_id, point_id, decision, datetime.now(), reason))
        return decision

    def _decide(self, badge_id: int, point_id: int):
        repo = self._repository
        badge = repo.find_badge(badge_id)
        if badge is None:
            return Decision.DENIED, "Пропуск не найден"
        if not self._identity_check.check(badge):
            return Decision.DENIED, "Пропуск заблокирован или личность не подтверждена"
        employee = repo.find_employee(badge.employee_id)
        if employee is None:
            return Decision.DENIED, "Сотрудник не найден"
        if not employee.active:
            return Decision.DENIED, "Сотрудник неактивен"
        point = repo.find_point(point_id)
        if point is None:
            return Decision.DENIED, "Точка доступа не найдена"
        permission = repo.find_permission(employee.id, point.room_id)
        if permission is None:
            return Decision.DENIED, "Нет права доступа"
        if permission.valid_until < date.today():
            return Decision.DENIED, "Срок разрешения истёк"
        return Decision.ALLOWED, ""


class PermissionService:
    def __init__(self, repository: AccessRepository):
        self._repository = repository

    def assign_permission(self, employee_id: int, room_id: int, valid_until: date) -> None:
        if self._repository.find_employee(employee_id) is None:
            raise ValueError("Сотрудник не найден")
        if all(room.id != room_id for room in self._repository.get_rooms()):
            raise ValueError("Помещение не найдено")
        if valid_until < date.today():
            raise ValueError("Срок действия уже истёк")
        self._repository.save_permission(Permission(0, employee_id, room_id, valid_until))

    def revoke_permission(self, permission_id: int) -> None:
        self._repository.delete_permission(permission_id)
