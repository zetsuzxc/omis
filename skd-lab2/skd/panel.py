import tkinter as tk
from datetime import date
from typing import Callable, List, Tuple

from skd.screens import (LoginScreen, HomeScreen, EventLogScreen, PermissionsScreen,
                         BadgesScreen, EmployeesScreen)

HEADER_BG, MENU_BG, MENU_SELECTED_BG = "#2f3a46", "#eef1f5", "#d5dbe5"
ADMINISTRATOR, GUARD = "Администратор", "Охранник"


class AdminPanel:
    _ACCOUNTS = {"admin": ("admin", ADMINISTRATOR), "guard": ("guard", GUARD)}
    _GUARD_SECTIONS = ("Главная", "Журнал событий")

    def __init__(self, repository, permission_service):
        self._repository = repository
        self._permission_service = permission_service
        self._role = None
        self._extra_sections: List[Tuple[str, Callable]] = []
        self._menu_buttons = {}
        self._window = None

    @property
    def repository(self):
        return self._repository

    @property
    def role(self):
        return self._role

    def add_section(self, name: str, screen_factory: Callable) -> None:
        self._extra_sections.append((name, screen_factory))

    def show(self) -> None:
        self._window = tk.Tk()
        self._window.title("СКД предприятия")
        self._window.geometry("1080x680")
        self._window.minsize(900, 560)
        self._window.protocol("WM_DELETE_WINDOW", self.close)
        header = tk.Frame(self._window, bg=HEADER_BG)
        header.pack(side="top", fill="x")
        tk.Label(header, text="СКД предприятия", bg=HEADER_BG, fg="white",
                 font=("Segoe UI", 13, "bold")).pack(side="left", padx=16, pady=10)
        self._logout_button = tk.Button(header, text="Выйти", command=self.log_out, relief="flat")
        self._user_label = tk.Label(header, bg=HEADER_BG, fg="white")
        body = tk.Frame(self._window)
        body.pack(fill="both", expand=True)
        self._menu = tk.Frame(body, bg=MENU_BG, width=190)
        self._menu.pack_propagate(False)
        self._content = tk.Frame(body)
        self._content.pack(side="right", fill="both", expand=True)
        self.show_login()
        self._window.mainloop()

    def close(self) -> None:
        self._window.destroy()

    def _show_screen(self, factory: Callable) -> None:
        for widget in self._content.winfo_children():
            widget.destroy()
        factory(self._content).pack(fill="both", expand=True)

    def _open(self, name: str, factory: Callable) -> None:
        if name not in [section_name for section_name, _ in self._sections_for_role()]:
            return
        self._show_screen(factory)
        for button_name, button in self._menu_buttons.items():
            button.config(bg=MENU_SELECTED_BG if button_name == name else MENU_BG)

    def _sections_for_role(self):
        base_sections = [("Главная", self.show_home), ("Сотрудники", self.show_employees),
                         ("Пропуска", self.show_badges), ("Права доступа", self.show_permissions),
                         ("Журнал событий", self.show_events)]
        if self._role == GUARD:
            return [section for section in base_sections if section[0] in self._GUARD_SECTIONS]
        if self._role != ADMINISTRATOR:
            return []
        extra = [(name, (lambda name=name, factory=factory: self._open(name, factory))) for name, factory in self._extra_sections]
        return base_sections + extra

    def _build_menu(self) -> None:
        for widget in self._menu.winfo_children():
            widget.destroy()
        self._menu_buttons = {}
        self._menu.pack(side="left", fill="y", before=self._content)
        for name, action in self._sections_for_role():
            button = tk.Button(self._menu, text=name, anchor="w", relief="flat", bg=MENU_BG,
                               padx=12, pady=6, command=action)
            button.pack(fill="x", padx=8, pady=2)
            self._menu_buttons[name] = button

    def show_login(self) -> None:
        self._role = None
        for widget in (self._menu, self._user_label, self._logout_button):
            widget.pack_forget()
        self._menu_buttons = {}
        self._show_screen(lambda parent: LoginScreen(parent, self))

    def log_in(self, login: str, password: str) -> bool:
        account = self._ACCOUNTS.get(login)
        if account is None or account[0] != password:
            return False
        self._role = account[1]
        self._user_label.config(text=self._role)
        self._logout_button.pack(side="right", padx=12, pady=8)
        self._user_label.pack(side="right", padx=4)
        self._build_menu()
        self.show_home()
        return True

    def log_out(self) -> None:
        self.show_login()

    def show_home(self) -> None:
        self._open("Главная", lambda parent: HomeScreen(parent, self))

    def show_employees(self) -> None:
        self._open("Сотрудники", lambda parent: EmployeesScreen(parent, self))

    def show_badges(self) -> None:
        self._open("Пропуска", lambda parent: BadgesScreen(parent, self))

    def show_permissions(self) -> None:
        self._open("Права доступа", lambda parent: PermissionsScreen(parent, self))

    def show_events(self) -> None:
        self._open("Журнал событий", lambda parent: EventLogScreen(parent, self))

    def _require_admin(self) -> None:
        if self._role != ADMINISTRATOR:
            raise PermissionError("Операция доступна только администратору")

    def save_permission(self, employee_id: int, room_id: int, valid_until: date) -> None:
        self._require_admin()
        self._permission_service.assign_permission(employee_id, room_id, valid_until)

    def revoke_permission(self, permission_id: int) -> None:
        self._require_admin()
        self._permission_service.revoke_permission(permission_id)

    def block_badge(self, badge_id: int) -> None:
        self._require_admin()
        badge = self._repository.find_badge(badge_id)
        if badge is not None:
            badge.active = False
            self._repository.save_badge(badge)

    def deactivate_employee(self, employee_id: int) -> None:
        self._require_admin()
        employee = self._repository.find_employee(employee_id)
        if employee is not None:
            employee.active = False
            self._repository.save_employee(employee)
