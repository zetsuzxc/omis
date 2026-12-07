import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import messagebox, ttk

from skd.model import Decision

DATE_FORMAT = "%d.%m.%Y"
TITLE_FONT = ("Segoe UI", 16, "bold")
NUMBER_FONT = ("Segoe UI", 18, "bold")


def parse_date(text: str) -> date:
    return datetime.strptime(text.strip(), DATE_FORMAT).date()


def _not_implemented() -> None:
    messagebox.showinfo("СКД предприятия",
                        "Эта операция в данной версии не реализована (внутренней логики нет).")


def _table(parent, columns):
    frame = ttk.Frame(parent)
    tree = ttk.Treeview(frame, columns=[column[0] for column in columns], show="headings",
                        selectmode="browse", height=10)
    for column_id, title, width in columns:
        tree.heading(column_id, text=title)
        tree.column(column_id, width=width, anchor="w")
    scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    tree.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    return frame, tree


def _card(parent, title, variable):
    frame = ttk.LabelFrame(parent, text=title, padding=10)
    ttk.Label(frame, textvariable=variable, font=NUMBER_FONT).pack()
    return frame


def _clear(tree) -> None:
    for row in tree.get_children():
        tree.delete(row)


def _owner_name(repo, badge_id):
    badge = repo.find_badge(badge_id)
    employee = repo.find_employee(badge.employee_id) if badge else None
    return employee.full_name if employee else "—"


def _badge_number(repo, id):
    badge = repo.find_badge(id)
    return badge.card_number if badge else f"?{id}"


def _point_name(repo, id):
    point = repo.find_point(id)
    return point.name if point else f"?{id}"


def _event_row(repo, event):
    return (event.timestamp.strftime("%d.%m.%Y %H:%M"), _badge_number(repo, event.badge_id),
            _owner_name(repo, event.badge_id), _point_name(repo, event.point_id),
            event.result.value, event.denial_reason or "—")


class LoginScreen(ttk.Frame):
    def __init__(self, parent, panel):
        super().__init__(parent)
        self._panel = panel
        frame = ttk.Frame(self, padding=24)
        frame.place(relx=0.5, rely=0.45, anchor="center")
        ttk.Label(frame, text="Авторизация", font=("Segoe UI", 20, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 12))
        self._login, self._password = tk.StringVar(), tk.StringVar()
        self._remember = tk.BooleanVar(value=False)
        ttk.Label(frame, text="Логин").grid(row=1, column=0, sticky="w")
        login_entry = ttk.Entry(frame, textvariable=self._login, width=34)
        login_entry.grid(row=2, column=0, pady=(0, 8))
        ttk.Label(frame, text="Пароль").grid(row=3, column=0, sticky="w")
        password_entry = ttk.Entry(frame, textvariable=self._password, show="•", width=34)
        password_entry.grid(row=4, column=0, pady=(0, 8))
        ttk.Checkbutton(frame, text="Запомнить меня", variable=self._remember).grid(
            row=5, column=0, sticky="w")
        self._error = ttk.Label(frame, text="", foreground="#c0392b")
        self._error.grid(row=6, column=0, sticky="w")
        ttk.Button(frame, text="Войти", command=self._log_in).grid(row=7, column=0, sticky="ew", pady=8)
        link = ttk.Label(frame, text="Восстановить доступ", foreground="#2a5db0", cursor="hand2")
        link.grid(row=8, column=0)
        link.bind("<Button-1>", lambda _: _not_implemented())
        ttk.Label(frame, text="Демо-вход: admin / admin  или  guard / guard",
                  foreground="#777").grid(row=9, column=0, pady=(12, 0))
        for field in (login_entry, password_entry):
            field.bind("<Return>", lambda _: self._log_in())
        login_entry.focus_set()

    def _log_in(self) -> None:
        if not self._panel.log_in(self._login.get().strip(), self._password.get()):
            self._error.config(text="Неверный логин или пароль")


class HomeScreen(ttk.Frame):
    def __init__(self, parent, panel):
        super().__init__(parent, padding=16)
        repo = panel.repository
        today = date.today()
        events = repo.find_events(today, today)
        ttk.Label(self, text="Главная", font=TITLE_FONT).grid(row=0, column=0, columnspan=2, sticky="w")
        cards = ttk.Frame(self)
        cards.grid(row=1, column=0, columnspan=2, sticky="ew", pady=8)
        data = (("Активных сотрудников", sum(employee.active for employee in repo.get_employees())),
                ("Активных пропусков", sum(badge.active for badge in repo.get_badges())),
                ("Отказов за сутки", sum(event.result == Decision.DENIED for event in events)),
                ("Точек доступа", len(repo.get_points())))
        for i, (title, value) in enumerate(data):
            _card(cards, title, tk.StringVar(value=str(value))).grid(
                row=0, column=i, padx=4, sticky="ew")
            cards.columnconfigure(i, weight=1)
        ttk.Label(self, text="Последние события", font=("Segoe UI", 12, "bold")).grid(
            row=2, column=0, sticky="w")
        frame, tree = _table(self, (("timestamp", "Время", 130), ("badge", "Пропуск", 90),
                                    ("point", "Точка", 200), ("result", "Результат", 110)))
        frame.grid(row=3, column=0, sticky="nsew")
        for event in sorted(events, key=lambda x: x.timestamp, reverse=True)[:8]:
            tree.insert("", "end", values=(event.timestamp.strftime("%d.%m.%Y %H:%M"),
                                           _badge_number(repo, event.badge_id),
                                           _point_name(repo, event.point_id), event.result.value))
        if panel.role == "Администратор":
            actions = ttk.LabelFrame(self, text="Быстрые действия", padding=10)
            actions.grid(row=3, column=1, sticky="n", padx=(12, 0))
            ttk.Button(actions, text="Добавить сотрудника", command=_not_implemented).pack(fill="x", pady=3)
            ttk.Button(actions, text="Выдать пропуск", command=_not_implemented).pack(fill="x", pady=3)
            ttk.Button(actions, text="Назначить доступ", command=panel.show_permissions).pack(fill="x", pady=3)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)


class EmployeesScreen(ttk.Frame):
    ALL_DEPARTMENTS = "Все подразделения"

    def __init__(self, parent, panel):
        super().__init__(parent, padding=16)
        self._panel, self._repo = panel, panel.repository
        ttk.Label(self, text="Сотрудники", font=TITLE_FONT).grid(row=0, column=0, columnspan=2, sticky="w")
        filters = ttk.Frame(self)
        filters.grid(row=1, column=0, columnspan=2, sticky="ew", pady=8)
        self._search = tk.StringVar()
        ttk.Entry(filters, textvariable=self._search, width=26).pack(side="left")
        self._department = tk.StringVar(value=self.ALL_DEPARTMENTS)
        combo = ttk.Combobox(filters, textvariable=self._department, state="readonly", width=24,
                             values=[self.ALL_DEPARTMENTS] + sorted({employee.department for employee in self._repo.get_employees()}))
        combo.pack(side="left", padx=8)
        ttk.Button(filters, text="Добавить", command=_not_implemented).pack(side="left", padx=2)
        ttk.Button(filters, text="Изменить", command=_not_implemented).pack(side="left", padx=2)
        ttk.Button(filters, text="Деактивировать", command=self._deactivate).pack(side="left", padx=2)
        frame, self._tree = _table(self, (("id", "Таб. №", 70), ("full_name", "ФИО", 260),
                                          ("department", "Подразделение", 170), ("status", "Статус", 90)))
        frame.grid(row=2, column=0, sticky="nsew")
        card = ttk.LabelFrame(self, text="Карточка сотрудника", padding=10)
        card.grid(row=2, column=1, sticky="n", padx=(12, 0))
        self._card_text = tk.StringVar(value="Выберите сотрудника в списке")
        ttk.Label(card, textvariable=self._card_text, justify="left", wraplength=220).pack(anchor="w")
        self._search.trace_add("write", lambda *_: self._refresh())
        combo.bind("<<ComboboxSelected>>", lambda _: self._refresh())
        self._tree.bind("<<TreeviewSelect>>", lambda _: self._show_card())
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self._refresh()

    def _refresh(self) -> None:
        _clear(self._tree)
        text = self._search.get().strip().lower()
        for employee in self._repo.get_employees():
            if text and text not in employee.full_name.lower():
                continue
            if self._department.get() not in (self.ALL_DEPARTMENTS, employee.department):
                continue
            self._tree.insert("", "end", iid=str(employee.id), values=(
                f"{employee.id:06d}", employee.full_name, employee.department, "Активен" if employee.active else "Неактивен"))

    def _show_card(self) -> None:
        selection = self._tree.selection()
        employee = self._repo.find_employee(int(selection[0])) if selection else None
        if employee:
            self._card_text.set(f"{employee.full_name}\nТаб. № {employee.id:06d}\nПодразделение: {employee.department}\n"
                                f"Статус: {'Активен' if employee.active else 'Неактивен'}")

    def _deactivate(self) -> None:
        selection = self._tree.selection()
        if not selection:
            messagebox.showwarning("Сотрудники", "Выберите сотрудника в списке.")
            return
        self._panel.deactivate_employee(int(selection[0]))
        self._refresh()


class BadgesScreen(ttk.Frame):
    def __init__(self, parent, panel):
        super().__init__(parent, padding=16)
        self._panel, self._repo = panel, panel.repository
        ttk.Label(self, text="Пропуска", font=TITLE_FONT).grid(row=0, column=0, columnspan=2, sticky="w")
        buttons = ttk.Frame(self)
        buttons.grid(row=1, column=0, columnspan=2, sticky="w", pady=8)
        ttk.Button(buttons, text="Выдать", command=_not_implemented).pack(side="left", padx=2)
        ttk.Button(buttons, text="Заблокировать", command=self._block).pack(side="left", padx=2)
        ttk.Button(buttons, text="Перевыпустить", command=_not_implemented).pack(side="left", padx=2)
        frame, self._tree = _table(self, (("number", "№ пропуска", 110), ("owner", "Владелец", 280),
                                          ("status", "Статус", 110)))
        frame.grid(row=2, column=0, sticky="nsew")
        details = ttk.LabelFrame(self, text="Сведения о пропуске", padding=10)
        details.grid(row=2, column=1, sticky="n", padx=(12, 0))
        self._text = tk.StringVar(value="Выберите пропуск в списке")
        ttk.Label(details, textvariable=self._text, justify="left", wraplength=240).pack(anchor="w")
        self._tree.bind("<<TreeviewSelect>>", lambda _: self._show_details())
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self._refresh()

    def _refresh(self) -> None:
        _clear(self._tree)
        for badge in self._repo.get_badges():
            self._tree.insert("", "end", iid=str(badge.id), values=(
                badge.card_number, _owner_name(self._repo, badge.id),
                "Действует" if badge.active else "Заблокирован"))

    def _show_details(self) -> None:
        selection = self._tree.selection()
        badge = self._repo.find_badge(int(selection[0])) if selection else None
        if badge:
            employee = self._repo.find_employee(badge.employee_id)
            self._text.set(f"№ пропуска: {badge.card_number}\nВладелец: {employee.full_name if employee else '—'}\n"
                           f"Подразделение: {employee.department if employee else '—'}\n"
                           f"Статус: {'Действует' if badge.active else 'Заблокирован'}")

    def _block(self) -> None:
        selection = self._tree.selection()
        if not selection:
            messagebox.showwarning("Пропуска", "Выберите пропуск в списке.")
            return
        self._panel.block_badge(int(selection[0]))
        self._refresh()


class PermissionsScreen(ttk.Frame):
    def __init__(self, parent, panel):
        super().__init__(parent, padding=16)
        self._panel, self._repo = panel, panel.repository
        self._employees = self._repo.get_employees()
        self._rooms = self._repo.get_rooms()
        ttk.Label(self, text="Права доступа", font=TITLE_FONT).grid(row=0, column=0, columnspan=2, sticky="w")
        form = ttk.LabelFrame(self, text="Назначение", padding=10)
        form.grid(row=1, column=0, sticky="nw", pady=8)
        ttk.Label(form, text="Сотрудник").grid(row=0, column=0, sticky="w")
        self._employee_select = ttk.Combobox(form, state="readonly", width=38,
                                             values=[f"{employee.id:06d} — {employee.full_name}" for employee in self._employees])
        self._employee_select.grid(row=0, column=1, pady=2, padx=6)
        ttk.Label(form, text="Помещение").grid(row=1, column=0, sticky="w")
        self._room_select = ttk.Combobox(form, state="readonly", width=38,
                                         values=[room.name for room in self._rooms])
        self._room_select.grid(row=1, column=1, pady=2, padx=6)
        ttk.Label(form, text="Действует до").grid(row=2, column=0, sticky="w")
        self._valid_until = tk.StringVar(value=(date.today() + timedelta(days=365)).strftime(DATE_FORMAT))
        ttk.Entry(form, textvariable=self._valid_until, width=14).grid(row=2, column=1, sticky="w", pady=2, padx=6)
        buttons = ttk.Frame(form)
        buttons.grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(buttons, text="Назначить", command=self._assign).pack(side="left", padx=2)
        ttk.Button(buttons, text="Отозвать выбранное", command=self._revoke).pack(side="left", padx=2)
        summary = ttk.LabelFrame(self, text="Сводка", padding=10)
        summary.grid(row=1, column=1, sticky="ne", padx=(12, 0), pady=8)
        self._active_count, self._expiring_count, self._expired_count = (tk.StringVar() for _ in range(3))
        for name, variable in (("Активных прав", self._active_count),
                               ("Истекают в течение 30 дней", self._expiring_count),
                               ("Истёкших", self._expired_count)):
            ttk.Label(summary, text=name).pack(anchor="w")
            ttk.Label(summary, textvariable=variable, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        frame, self._tree = _table(self, (("employee", "Сотрудник", 230), ("room", "Помещение", 200),
                                          ("until", "Действует до", 110), ("status", "Статус", 90)))
        frame.grid(row=2, column=0, columnspan=2, sticky="nsew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self._refresh()

    @staticmethod
    def _status(until: date) -> str:
        remaining = (until - date.today()).days
        return "Истекло" if remaining < 0 else "Истекает" if remaining <= 30 else "Активно"

    def _refresh(self) -> None:
        _clear(self._tree)
        counts = {"Активно": 0, "Истекает": 0, "Истекло": 0}
        rooms = {room.id: room.name for room in self._rooms}
        for permission in self._repo.get_permissions():
            status = self._status(permission.valid_until)
            counts[status] += 1
            employee = self._repo.find_employee(permission.employee_id)
            self._tree.insert("", "end", iid=str(permission.id), values=(
                employee.full_name if employee else "—", rooms.get(permission.room_id, "—"),
                permission.valid_until.strftime(DATE_FORMAT), status))
        self._active_count.set(str(counts["Активно"] + counts["Истекает"]))
        self._expiring_count.set(str(counts["Истекает"]))
        self._expired_count.set(str(counts["Истекло"]))

    def _assign(self) -> None:
        employee_index, room_index = self._employee_select.current(), self._room_select.current()
        if employee_index < 0 or room_index < 0:
            messagebox.showwarning("Права доступа", "Выберите сотрудника и помещение.")
            return
        try:
            valid_until = parse_date(self._valid_until.get())
        except ValueError:
            messagebox.showerror("Права доступа", "Введите дату в формате ДД.ММ.ГГГГ.")
            return
        try:
            self._panel.save_permission(self._employees[employee_index].id, self._rooms[room_index].id, valid_until)
        except ValueError as error:
            messagebox.showerror("Права доступа", str(error))
            return
        self._refresh()

    def _revoke(self) -> None:
        selection = self._tree.selection()
        if not selection:
            messagebox.showwarning("Права доступа", "Выберите право в таблице.")
            return
        self._panel.revoke_permission(int(selection[0]))
        self._refresh()


class EventLogScreen(ttk.Frame):
    def __init__(self, parent, panel):
        super().__init__(parent, padding=16)
        self._repo = panel.repository
        self._points = self._repo.get_points()
        ttk.Label(self, text="Журнал событий", font=TITLE_FONT).grid(row=0, column=0, columnspan=2, sticky="w")
        filters = ttk.LabelFrame(self, text="Фильтры", padding=8)
        filters.grid(row=1, column=0, columnspan=2, sticky="ew", pady=8)
        today = date.today()
        self._start = tk.StringVar(value=(today - timedelta(days=30)).strftime(DATE_FORMAT))
        self._end = tk.StringVar(value=today.strftime(DATE_FORMAT))
        ttk.Label(filters, text="С").pack(side="left")
        ttk.Entry(filters, textvariable=self._start, width=11).pack(side="left", padx=(2, 8))
        ttk.Label(filters, text="По").pack(side="left")
        ttk.Entry(filters, textvariable=self._end, width=11).pack(side="left", padx=(2, 8))
        self._point_select = ttk.Combobox(filters, state="readonly", width=22,
                                          values=["Все точки доступа"] + [point.name for point in self._points])
        self._point_select.current(0)
        self._point_select.pack(side="left", padx=4)
        self._result_select = ttk.Combobox(filters, state="readonly", width=16,
                                           values=["Все результаты", Decision.ALLOWED.value, Decision.DENIED.value])
        self._result_select.current(0)
        self._result_select.pack(side="left", padx=4)
        ttk.Button(filters, text="Применить", command=self._apply).pack(side="left", padx=8)
        frame, self._tree = _table(self, (("timestamp", "Время", 125), ("badge", "Пропуск", 80),
                                          ("employee", "Сотрудник", 200), ("point", "Точка", 160),
                                          ("result", "Результат", 90), ("reason", "Причина", 200)))
        frame.grid(row=2, column=0, sticky="nsew")
        self._tree.tag_configure("denied", foreground="#c0392b")
        totals = ttk.LabelFrame(self, text="За период", padding=10)
        totals.grid(row=2, column=1, sticky="n", padx=(12, 0))
        self._allowed_count, self._denied_count = tk.StringVar(), tk.StringVar()
        ttk.Label(totals, text="Разрешённых").pack(anchor="w")
        ttk.Label(totals, textvariable=self._allowed_count, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        ttk.Label(totals, text="Отказов").pack(anchor="w")
        ttk.Label(totals, textvariable=self._denied_count, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self._apply()

    def _apply(self) -> None:
        try:
            start, end = parse_date(self._start.get()), parse_date(self._end.get())
        except ValueError:
            messagebox.showerror("Журнал событий", "Введите даты в формате ДД.ММ.ГГГГ.")
            return
        point_index = self._point_select.current()
        result = self._result_select.get()
        events = self._repo.find_events(start, end)
        if point_index > 0:
            events = [event for event in events if event.point_id == self._points[point_index - 1].id]
        if result in (Decision.ALLOWED.value, Decision.DENIED.value):
            events = [event for event in events if event.result.value == result]
        _clear(self._tree)
        for event in reversed(events):
            self._tree.insert("", "end", values=_event_row(self._repo, event),
                              tags=("denied",) if event.result == Decision.DENIED else ())
        self._allowed_count.set(str(sum(event.result == Decision.ALLOWED for event in events)))
        self._denied_count.set(str(sum(event.result == Decision.DENIED for event in events)))
