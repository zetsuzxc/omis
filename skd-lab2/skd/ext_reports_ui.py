import tkinter as tk
from datetime import date, timedelta
from tkinter import messagebox, ttk

from skd.screens import DATE_FORMAT, parse_date


class ReportsScreen(ttk.Frame):
    def __init__(self, parent, report_service):
        super().__init__(parent, padding=16)
        self._service = report_service
        self._report = None
        ttk.Label(self, text="Отчёты", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        panel = ttk.LabelFrame(self, text="Период", padding=8)
        panel.pack(fill="x", pady=8)
        today = date.today()
        self._start = tk.StringVar(value=(today - timedelta(days=30)).strftime(DATE_FORMAT))
        self._end = tk.StringVar(value=today.strftime(DATE_FORMAT))
        ttk.Label(panel, text="С").pack(side="left")
        ttk.Entry(panel, textvariable=self._start, width=11).pack(side="left", padx=(2, 8))
        ttk.Label(panel, text="По").pack(side="left")
        ttk.Entry(panel, textvariable=self._end, width=11).pack(side="left", padx=(2, 8))
        ttk.Button(panel, text="Построить отчёт", command=self.show_report).pack(side="left", padx=8)
        ttk.Button(panel, text="Выгрузить в CSV", command=self.download_report).pack(side="left")
        self._output = tk.Text(self, height=14, state="disabled", wrap="word")
        self._output.pack(fill="both", expand=True)

    def choose_period(self):
        try:
            return parse_date(self._start.get()), parse_date(self._end.get())
        except ValueError:
            messagebox.showerror("Отчёты", "Введите даты в формате ДД.ММ.ГГГГ.")
            return None

    def show_report(self) -> None:
        period = self.choose_period()
        if period is None:
            return
        self._report = report = self._service.create_attendance_report(*period)
        lines = [f"Период: {report.period_start:{DATE_FORMAT}} — {report.period_end:{DATE_FORMAT}}",
                 f"Разрешённых проходов: {report.allowed_passes}", f"Отказов: {report.denials}",
                 "", "События по точкам доступа:"]
        lines += [f"  точка {point_id}: {count}" for point_id, count in sorted(report.by_point.items())]
        self._output.config(state="normal")
        self._output.delete("1.0", "end")
        self._output.insert("1.0", "\n".join(lines))
        self._output.config(state="disabled")

    def download_report(self) -> None:
        if self._report is None:
            self.show_report()
        if self._report is not None:
            path = self._service.export(self._report)
            messagebox.showinfo("Отчёты", f"Отчёт сохранён: {path.resolve()}")
