"""Окно «Экран отчётов» (направление 3)."""
import tkinter as tk
from datetime import date, timedelta
from tkinter import messagebox, ttk

from skd.screens import ФОРМАТ_ДАТЫ, разобратьДату


class ЭкранОтчётов(ttk.Frame):
    def __init__(self, родитель, сервисОтчётов):
        super().__init__(родитель, padding=16)
        self._сервис = сервисОтчётов
        self._отчёт = None
        ttk.Label(self, text="Отчёты", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        панель = ttk.LabelFrame(self, text="Период", padding=8)
        панель.pack(fill="x", pady=8)
        сегодня = date.today()
        self._с = tk.StringVar(value=(сегодня - timedelta(days=30)).strftime(ФОРМАТ_ДАТЫ))
        self._по = tk.StringVar(value=сегодня.strftime(ФОРМАТ_ДАТЫ))
        ttk.Label(панель, text="С").pack(side="left")
        ttk.Entry(панель, textvariable=self._с, width=11).pack(side="left", padx=(2, 8))
        ttk.Label(панель, text="По").pack(side="left")
        ttk.Entry(панель, textvariable=self._по, width=11).pack(side="left", padx=(2, 8))
        ttk.Button(панель, text="Построить отчёт", command=self.показатьОтчёт).pack(side="left", padx=8)
        ttk.Button(панель, text="Выгрузить в CSV", command=self.скачатьОтчёт).pack(side="left")
        self._вывод = tk.Text(self, height=14, state="disabled", wrap="word")
        self._вывод.pack(fill="both", expand=True)

    def выбратьПериод(self):
        try:
            return разобратьДату(self._с.get()), разобратьДату(self._по.get())
        except ValueError:
            messagebox.showerror("Отчёты", "Введите даты в формате ДД.ММ.ГГГГ.")
            return None

    def показатьОтчёт(self) -> None:
        период = self.выбратьПериод()
        if период is None:
            return
        self._отчёт = о = self._сервис.создатьОтчётПосещаемости(*период)
        строки = [f"Период: {о.началоПериода:{ФОРМАТ_ДАТЫ}} — {о.конецПериода:{ФОРМАТ_ДАТЫ}}",
                  f"Разрешённых проходов: {о.разрешённыхПроходов}", f"Отказов: {о.отказов}",
                  "", "События по точкам доступа:"]
        строки += [f"  точка {код}: {число}" for код, число in sorted(о.поТочкам.items())]
        self._вывод.config(state="normal")
        self._вывод.delete("1.0", "end")
        self._вывод.insert("1.0", "\n".join(строки))
        self._вывод.config(state="disabled")

    def скачатьОтчёт(self) -> None:
        if self._отчёт is None:
            self.показатьОтчёт()
        if self._отчёт is not None:
            путь = self._сервис.экспортировать(self._отчёт)
            messagebox.showinfo("Отчёты", f"Отчёт сохранён: {путь.resolve()}")
