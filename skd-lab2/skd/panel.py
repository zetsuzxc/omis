"""«Панель администратора» (<<UI>>): главное окно, навигация между экранами,
обработка действий пользователя."""
import tkinter as tk
from datetime import date
from typing import Callable, List, Tuple

from skd.screens import (ЭкранАвторизации, ЭкранГлавной, ЭкранЖурнала, ЭкранПрав,
                         ЭкранПропусков, ЭкранСотрудников)

ШАПКА, МЕНЮ, МЕНЮ_ВЫБРАНО = "#2f3a46", "#eef1f5", "#d5dbe5"
АДМИНИСТРАТОР, ОХРАННИК = "Администратор", "Охранник"


class ПанельАдминистратора:
    # демо-учётки (в модели авторизации нет): логин -> (пароль, роль)
    _УЧЁТНЫЕ_ЗАПИСИ = {"admin": ("admin", АДМИНИСТРАТОР), "guard": ("guard", ОХРАННИК)}
    _РАЗДЕЛЫ_ОХРАННИКА = ("Главная", "Журнал событий")

    def __init__(self, репозиторий, сервисРазрешений):
        self._репозиторий = репозиторий
        self._сервисРазрешений = сервисРазрешений
        self._роль = None
        self._дополнительные: List[Tuple[str, Callable]] = []
        self._кнопкиМеню = {}
        self._окно = None

    @property
    def репозиторий(self):
        return self._репозиторий

    @property
    def роль(self):
        return self._роль

    # ---- точка расширения (направление 3 добавляет раздел «Отчёты») ----
    def добавитьРаздел(self, название: str, фабрикаЭкрана: Callable) -> None:
        self._дополнительные.append((название, фабрикаЭкрана))

    # ---- окно ----
    def показать(self) -> None:
        self._окно = tk.Tk()
        self._окно.title("СКД предприятия")
        self._окно.geometry("1080x680")
        self._окно.minsize(900, 560)
        self._окно.protocol("WM_DELETE_WINDOW", self.закрыть)
        шапка = tk.Frame(self._окно, bg=ШАПКА)
        шапка.pack(side="top", fill="x")
        tk.Label(шапка, text="СКД предприятия", bg=ШАПКА, fg="white",
                 font=("Segoe UI", 13, "bold")).pack(side="left", padx=16, pady=10)
        self._кнопкаВыхода = tk.Button(шапка, text="Выйти", command=self.выйти, relief="flat")
        self._подписьПользователя = tk.Label(шапка, bg=ШАПКА, fg="white")
        тело = tk.Frame(self._окно)
        тело.pack(fill="both", expand=True)
        self._меню = tk.Frame(тело, bg=МЕНЮ, width=190)
        self._меню.pack_propagate(False)
        self._содержимое = tk.Frame(тело)
        self._содержимое.pack(side="right", fill="both", expand=True)
        self.показатьАвторизацию()
        self._окно.mainloop()

    def закрыть(self) -> None:
        self._окно.destroy()

    def _показатьЭкран(self, фабрика: Callable) -> None:
        for виджет in self._содержимое.winfo_children():
            виджет.destroy()
        фабрика(self._содержимое).pack(fill="both", expand=True)

    def _открыть(self, название: str, фабрика: Callable) -> None:
        if название not in [н for н, _ in self._разделыДляРоли()]:
            return
        self._показатьЭкран(фабрика)
        for имя, кнопка in self._кнопкиМеню.items():
            кнопка.config(bg=МЕНЮ_ВЫБРАНО if имя == название else МЕНЮ)

    def _разделыДляРоли(self):
        базовые = [("Главная", self.показатьГлавную), ("Сотрудники", self.показатьСотрудников),
                   ("Пропуска", self.показатьПропуска), ("Права доступа", self.показатьПрава),
                   ("Журнал событий", self.показатьСобытия)]
        if self._роль == ОХРАННИК:
            return [р for р in базовые if р[0] in self._РАЗДЕЛЫ_ОХРАННИКА]
        if self._роль != АДМИНИСТРАТОР:
            return []
        доп = [(н, (lambda н=н, ф=ф: self._открыть(н, ф))) for н, ф in self._дополнительные]
        return базовые + доп

    def _построитьМеню(self) -> None:
        for виджет in self._меню.winfo_children():
            виджет.destroy()
        self._кнопкиМеню = {}
        self._меню.pack(side="left", fill="y", before=self._содержимое)
        for название, действие in self._разделыДляРоли():
            кнопка = tk.Button(self._меню, text=название, anchor="w", relief="flat", bg=МЕНЮ,
                               padx=12, pady=6, command=действие)
            кнопка.pack(fill="x", padx=8, pady=2)
            self._кнопкиМеню[название] = кнопка

    # ---- навигация (рис. 10) ----
    def показатьАвторизацию(self) -> None:
        self._роль = None
        for виджет in (self._меню, self._подписьПользователя, self._кнопкаВыхода):
            виджет.pack_forget()
        self._кнопкиМеню = {}
        self._показатьЭкран(lambda родитель: ЭкранАвторизации(родитель, self))

    def войти(self, логин: str, пароль: str) -> bool:
        запись = self._УЧЁТНЫЕ_ЗАПИСИ.get(логин)
        if запись is None or запись[0] != пароль:
            return False
        self._роль = запись[1]
        self._подписьПользователя.config(text=self._роль)
        self._кнопкаВыхода.pack(side="right", padx=12, pady=8)
        self._подписьПользователя.pack(side="right", padx=4)
        self._построитьМеню()
        self.показатьГлавную()
        return True

    def выйти(self) -> None:
        self.показатьАвторизацию()

    def показатьГлавную(self) -> None:
        self._открыть("Главная", lambda р: ЭкранГлавной(р, self))

    def показатьСотрудников(self) -> None:
        self._открыть("Сотрудники", lambda р: ЭкранСотрудников(р, self))

    def показатьПропуска(self) -> None:
        self._открыть("Пропуска", lambda р: ЭкранПропусков(р, self))

    def показатьПрава(self) -> None:
        self._открыть("Права доступа", lambda р: ЭкранПрав(р, self))

    def показатьСобытия(self) -> None:
        self._открыть("Журнал событий", lambda р: ЭкранЖурнала(р, self))

    # ---- обработка действий пользователя (только администратор) ----
    def _требуетсяАдминистратор(self) -> None:
        if self._роль != АДМИНИСТРАТОР:
            raise PermissionError("Операция доступна только администратору")

    def сохранитьРазрешение(self, кодСотрудника: int, кодПомещения: int, срок: date) -> None:
        self._требуетсяАдминистратор()
        self._сервисРазрешений.назначитьРазрешение(кодСотрудника, кодПомещения, срок)

    def отозватьРазрешение(self, кодРазрешения: int) -> None:
        self._требуетсяАдминистратор()
        self._сервисРазрешений.отозватьРазрешение(кодРазрешения)

    def заблокироватьПропуск(self, кодПропуска: int) -> None:
        self._требуетсяАдминистратор()
        пропуск = self._репозиторий.найтиПропуск(кодПропуска)
        if пропуск is not None:
            пропуск.активен = False
            self._репозиторий.сохранитьПропуск(пропуск)

    def деактивироватьСотрудника(self, кодСотрудника: int) -> None:
        self._требуетсяАдминистратор()
        сотрудник = self._репозиторий.найтиСотрудника(кодСотрудника)
        if сотрудник is not None:
            сотрудник.активен = False
            self._репозиторий.сохранитьСотрудника(сотрудник)
