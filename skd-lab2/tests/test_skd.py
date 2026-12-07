import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from skd.ext_biometrics import (BiometricCheck, CheckFactory,
                                BiometricScannerEmulator)
from skd.ext_notifications import (ThreatHandler, EmailChannel, EventBus,
                                   NotifyingRepository)
from skd.ext_reports import CsvExporter, StatisticsAggregator, ReportService
from skd.model import Decision
from skd.repository import DatabaseRepository
from skd.services import CardCheck, AccessCheckService, PermissionService


class AccessCheckTest(unittest.TestCase):
    def setUp(self):
        self.repo = DatabaseRepository.with_demo_data()
        self.service = AccessCheckService(self.repo, CardCheck())
        self.events_before = len(self.repo.find_events(date.today(), date.today()))

    def _assert_decision(self, badge_id, point_id, expected, reason=""):
        self.assertEqual(self.service.check_access(badge_id, point_id), expected)
        last = max(self.repo.find_events(date.today(), date.today()), key=lambda event: event.id)
        self.assertEqual(last.result, expected)
        self.assertEqual(last.denial_reason, reason)

    def test_allowed(self):
        self._assert_decision(342, 1, Decision.ALLOWED)

    def test_blocked_badge(self):
        self._assert_decision(312, 1, Decision.DENIED, "Пропуск заблокирован или личность не подтверждена")

    def test_badge_not_found(self):
        self._assert_decision(999, 1, Decision.DENIED, "Пропуск не найден")

    def test_inactive_employee(self):
        self._assert_decision(427, 1, Decision.DENIED, "Сотрудник неактивен")

    def test_no_permission(self):
        self._assert_decision(519, 3, Decision.DENIED, "Нет права доступа")

    def test_permission_expired(self):
        self._assert_decision(276, 5, Decision.DENIED, "Срок разрешения истёк")

    def test_point_not_found(self):
        self._assert_decision(342, 99, Decision.DENIED, "Точка доступа не найдена")

    def test_event_saved_for_every_outcome(self):
        for badge_id, point_id in ((342, 1), (312, 1), (999, 1)):
            self.service.check_access(badge_id, point_id)
        self.assertEqual(len(self.repo.find_events(date.today(), date.today())), self.events_before + 3)


class PermissionsTest(unittest.TestCase):
    def test_assign_and_revoke(self):
        repo = DatabaseRepository.with_demo_data()
        service = PermissionService(repo)
        service.assign_permission(519, 3, date.today() + timedelta(days=5))
        permission = repo.find_permission(519, 3)
        self.assertIsNotNone(permission)
        service.revoke_permission(permission.id)
        self.assertIsNone(repo.find_permission(519, 3))

    def test_errors(self):
        service = PermissionService(DatabaseRepository.with_demo_data())
        with self.assertRaises(ValueError):
            service.assign_permission(1, 1, date.today())
        with self.assertRaises(ValueError):
            service.assign_permission(342, 99, date.today())
        with self.assertRaises(ValueError):
            service.assign_permission(342, 1, date.today() - timedelta(days=1))


class ExtensionsTest(unittest.TestCase):
    def test_factory_and_biometrics(self):
        factory = CheckFactory(BiometricScannerEmulator(matches=False))
        self.assertIsInstance(factory.create_check("card"), CardCheck)
        check = factory.create_check("biometric")
        self.assertIsInstance(check, BiometricCheck)
        repo = DatabaseRepository.with_demo_data()
        self.assertFalse(check.check(repo.find_badge(342)))
        service = AccessCheckService(repo, check)
        self.assertEqual(service.check_access(342, 1), Decision.DENIED)
        with self.assertRaises(ValueError):
            factory.create_check("retina")

    def test_notification_after_three_denials(self):
        channel = EmailChannel()
        bus = EventBus()
        bus.subscribe(ThreatHandler(channel, threshold=3))
        repo = NotifyingRepository(DatabaseRepository.with_demo_data(), bus)
        service = AccessCheckService(repo, CardCheck())
        for _ in range(2):
            service.check_access(312, 1)
        self.assertEqual(channel.sent, [])
        service.check_access(312, 1)
        self.assertEqual(len(channel.sent), 1)
        service.check_access(312, 1)
        self.assertEqual(len(channel.sent), 1)

    def test_report_and_csv(self):
        repo = DatabaseRepository.with_demo_data()
        service = ReportService(repo, StatisticsAggregator(), CsvExporter(tempfile.gettempdir()))
        report = service.create_attendance_report(date.today(), date.today())
        self.assertEqual((report.allowed_passes, report.denials), (3, 3))
        self.assertEqual(sum(report.by_point.values()), 6)
        self.assertEqual(sum(service.create_denials_report(date.today(), date.today()).by_point.values()), 3)
        path = service.export(report)
        self.assertTrue(path.exists())
        self.assertIn("Отказов;3", path.read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    unittest.main()
