from typing import Callable, Optional

from skd.ext_biometrics import CheckFactory, BiometricScannerEmulator
from skd.ext_notifications import NotificationSetup
from skd.ext_reports import ReportSetup
from skd.panel import AdminPanel
from skd.repository import DatabaseRepository, AccessRepository
from skd.services import (CardCheck, IdentityCheck, AccessCheckService,
                          PermissionService)


class AppContext:
    def __init__(self, repository_wrapper: Optional[Callable[[AccessRepository], AccessRepository]] = None,
                 identity_check: Optional[IdentityCheck] = None):
        self._repository_wrapper = repository_wrapper
        self._identity_check = identity_check

    def create_services(self) -> None:
        repository = DatabaseRepository.with_demo_data()
        if self._repository_wrapper is not None:
            repository = self._repository_wrapper(repository)
        self.repository = repository
        self.access_check_service = AccessCheckService(
            repository, self._identity_check or CardCheck())
        self.permission_service = PermissionService(repository)
        self.admin_panel = AdminPanel(repository, self.permission_service)

class Application:
    def __init__(self, base_version: bool = False, check_type: str = "card"):
        self._base_version = base_version
        self._check_type = check_type

    def run(self) -> None:
        wrapper, check = None, None
        if not self._base_version:
            wrapper = NotificationSetup().create_repository
            check = CheckFactory(BiometricScannerEmulator()).create_check(
                self._check_type)
        context = AppContext(wrapper, check)
        context.create_services()
        if not self._base_version:
            setup = ReportSetup(context.repository)
            context.admin_panel.add_section("Отчёты", setup.create_reports_screen)
        context.admin_panel.show()
