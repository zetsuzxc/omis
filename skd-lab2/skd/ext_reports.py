import csv
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Dict, List

from skd.model import Decision, AccessEvent
from skd.repository import AccessRepository


@dataclass
class Report:
    period_start: date
    period_end: date
    allowed_passes: int
    denials: int
    by_point: Dict[int, int] = field(default_factory=dict)


class StatisticsAggregator:
    def count_allowed(self, events: List[AccessEvent]) -> int:
        return sum(1 for event in events if event.result == Decision.ALLOWED)

    def count_denials(self, events: List[AccessEvent]) -> int:
        return sum(1 for event in events if event.result == Decision.DENIED)

    def group_by_point(self, events: List[AccessEvent]) -> Dict[int, int]:
        counts: Dict[int, int] = {}
        for event in events:
            counts[event.point_id] = counts.get(event.point_id, 0) + 1
        return counts


class ReportExporter(ABC):
    @abstractmethod
    def export(self, report: Report) -> Path: ...


class CsvExporter(ReportExporter):
    def __init__(self, folder: str = "."):
        self._folder = Path(folder)

    def export(self, report: Report) -> Path:
        path = self._folder / f"report_{report.period_start:%Y%m%d}_{report.period_end:%Y%m%d}.csv"
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerow(["Показатель", "Значение"])
            writer.writerow(["Начало периода", report.period_start.isoformat()])
            writer.writerow(["Конец периода", report.period_end.isoformat()])
            writer.writerow(["Разрешённых проходов", report.allowed_passes])
            writer.writerow(["Отказов", report.denials])
            for point_id, count in sorted(report.by_point.items()):
                writer.writerow([f"Точка {point_id}", count])
        return path


class ReportService:
    def __init__(self, repository: AccessRepository, aggregator: StatisticsAggregator,
                 exporter: ReportExporter):
        self._repository = repository
        self._aggregator = aggregator
        self._exporter = exporter

    def create_attendance_report(self, start: date, end: date) -> Report:
        events = self._repository.find_events(start, end)
        return Report(start, end, self._aggregator.count_allowed(events),
                      self._aggregator.count_denials(events),
                      self._aggregator.group_by_point(events))

    def create_denials_report(self, start: date, end: date) -> Report:
        events = self._repository.find_events(start, end)
        denied = [event for event in events if event.result == Decision.DENIED]
        return Report(start, end, self._aggregator.count_allowed(events),
                      len(denied), self._aggregator.group_by_point(denied))

    def export(self, report: Report) -> Path:
        return self._exporter.export(report)


class ReportSetup:
    def __init__(self, repository: AccessRepository, export_folder: str = "."):
        self._repository = repository
        self._folder = export_folder
        self._service = None

    def create_report_service(self) -> ReportService:
        if self._service is None:
            self._service = ReportService(self._repository, StatisticsAggregator(),
                                          CsvExporter(self._folder))
        return self._service

    def create_reports_screen(self, parent):
        from skd.ext_reports_ui import ReportsScreen
        return ReportsScreen(parent, self.create_report_service())
