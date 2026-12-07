import logging
from abc import ABC, abstractmethod
from typing import Dict, List

from skd.model import Decision, AccessEvent
from skd.repository import AccessRepository

logger = logging.getLogger("skd.notifications")


class EventHandler(ABC):
    @abstractmethod
    def handle_event(self, event: AccessEvent) -> None: ...


class NotificationChannel(ABC):
    @abstractmethod
    def send(self, message: str) -> None: ...


class EmailChannel(NotificationChannel):
    def __init__(self, address: str = "security@example.com"):
        self._address = address
        self.sent: List[str] = []

    def send(self, message: str) -> None:
        self.sent.append(message)
        logger.warning("[почта → %s] %s", self._address, message)


class EventBus:
    def __init__(self) -> None:
        self._subscribers: List[EventHandler] = []

    def subscribe(self, handler: EventHandler) -> None:
        self._subscribers.append(handler)

    def publish(self, event: AccessEvent) -> None:
        for handler in self._subscribers:
            handler.handle_event(event)


class ThreatHandler(EventHandler):
    def __init__(self, channel: NotificationChannel, threshold: int = 3):
        self._channel = channel
        self._threshold = threshold
        self._consecutive_denials: Dict[int, int] = {}

    def handle_event(self, event: AccessEvent) -> None:
        badge_id = event.badge_id
        if event.result == Decision.ALLOWED:
            self._consecutive_denials[badge_id] = 0
            return
        self._consecutive_denials[badge_id] = self._consecutive_denials.get(badge_id, 0) + 1
        if self._consecutive_denials[badge_id] == self._threshold:
            self._channel.send(f"Подозрительная активность: {self._threshold} отказа подряд "
                               f"по пропуску {badge_id} (последняя причина: {event.denial_reason})")


class NotifyingRepository(AccessRepository):
    def __init__(self, inner: AccessRepository, bus: EventBus):
        self._inner = inner
        self._bus = bus

    def save_event(self, event):
        self._inner.save_event(event)
        self._bus.publish(event)

    def find_badge(self, id): return self._inner.find_badge(id)
    def find_employee(self, id): return self._inner.find_employee(id)
    def find_point(self, id): return self._inner.find_point(id)
    def find_permission(self, employee_id, room_id): return self._inner.find_permission(employee_id, room_id)
    def save_permission(self, permission): self._inner.save_permission(permission)
    def delete_permission(self, id): self._inner.delete_permission(id)
    def find_events(self, start, end): return self._inner.find_events(start, end)
    def get_employees(self): return self._inner.get_employees()
    def get_badges(self): return self._inner.get_badges()
    def get_rooms(self): return self._inner.get_rooms()
    def get_points(self): return self._inner.get_points()
    def get_permissions(self): return self._inner.get_permissions()
    def save_employee(self, employee): self._inner.save_employee(employee)
    def save_badge(self, badge): self._inner.save_badge(badge)


class NotificationSetup:
    def create_repository(self, inner: AccessRepository) -> NotifyingRepository:
        bus = EventBus()
        bus.subscribe(ThreatHandler(EmailChannel()))
        return NotifyingRepository(inner, bus)
