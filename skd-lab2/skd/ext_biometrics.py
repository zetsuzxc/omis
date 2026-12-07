from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from skd.model import Badge
from skd.services import CardCheck, IdentityCheck


@dataclass
class BiometricSample:
    template_code: str
    captured_at: datetime


class BiometricScanner(ABC):
    @abstractmethod
    def read_sample(self) -> BiometricSample: ...

    @abstractmethod
    def match_sample(self, sample: BiometricSample, employee_id: int) -> bool: ...


class BiometricScannerEmulator(BiometricScanner):
    def __init__(self, matches: bool = True):
        self._matches = matches

    def read_sample(self) -> BiometricSample:
        return BiometricSample("emulation", datetime.now())

    def match_sample(self, sample: BiometricSample, employee_id: int) -> bool:
        return self._matches


class BiometricCheck(IdentityCheck):
    def __init__(self, scanner: BiometricScanner):
        self._scanner = scanner

    def check(self, badge: Badge) -> bool:
        sample = self._scanner.read_sample()
        return self._scanner.match_sample(sample, badge.employee_id)


class CheckFactory:
    def __init__(self, scanner: BiometricScanner):
        self._scanner = scanner

    def create_check(self, kind: str) -> IdentityCheck:
        if kind == "card":
            return CardCheck()
        if kind == "biometric":
            return BiometricCheck(self._scanner)
        raise ValueError(f"Неизвестный тип проверки: {kind}")
