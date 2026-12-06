"""Окна интерфейса (по макетам). Логики нет: действия пользователя
передаются в «Панель администратора», данные читаются из репозитория."""
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import messagebox, ttk

from skd.model import Решение

ФОРМАТ_ДАТЫ = "%d.%m.%Y"
ЗАГОЛОВОК = ("Segoe UI", 16, "bold")
ЦИФРА = ("Segoe UI", 18, "bold")


def разобратьДату(текст: str) -> date:
    return datetime.strptime(текст.strip(), ФОРМАТ_ДАТЫ).date()


def _заглушка() -> None:
    messagebox.showinfo("СКД предприятия",
                        "Эта операция в данной версии не реализована (внутренней логики нет).")


def _таблица(родитель, колонки):
    рамка = ttk.Frame(родитель)
    дерево = ttk.Treeview(рамка, columns=[к[0] for к in колонки], show="headings",
                          selectmode="browse", height=10)
    for ид, заголовок, ширина in колонки:
        дерево.heading(ид, text=заголовок)
        дерево.column(ид, width=ширина, anchor="w")
    полоса = ttk.Scrollbar(рамка, orient="vertical", command=дерево.yview)
    дерево.configure(yscrollcommand=полоса.set)
    дерево.pack(side="left", fill="both", expand=True)
    полоса.pack(side="right", fill="y")
    return рамка, дерево


def _карточка(родитель, заголовок, переменная):
    рамка = ttk.LabelFrame(родитель, text=заголовок, padding=10)
    ttk.Label(рамка, textvariable=переменная, font=ЦИФРА).pack()
    return рамка


def _очистить(дерево) -> None:
    for строка in дерево.get_children():
        дерево.delete(строка)


def _фиоПоПропуску(репо, кодПропуска):
    пропуск = репо.найтиПропуск(кодПропуска)
    сотрудник = репо.найтиСотрудника(пропуск.кодСотрудника) if пропуск else None
    return сотрудник.ФИО if сотрудник else "—"


def _номерПропуска(репо, код):
    пропуск = репо.найтиПропуск(код)
    return пропуск.номерКарты if пропуск else f"?{код}"


def _названиеТочки(репо, код):
    точка = репо.найтиТочку(код)
    return точка.название if точка else f"?{код}"


def _строкаСобытия(репо, е):
    return (е.время.strftime("%d.%m.%Y %H:%M"), _номерПропуска(репо, е.кодПропуска),
            _фиоПоПропуску(репо, е.кодПропуска), _названиеТочки(репо, е.кодТочки),
            е.результат.value, е.причинаОтказа or "—")


class ЭкранАвторизации(ttk.Frame):
    def __init__(self, родитель, панель):
        super().__init__(родитель)
        self._панель = панель
        рамка = ttk.Frame(self, padding=24)
        рамка.place(relx=0.5, rely=0.45, anchor="center")
        ttk.Label(рамка, text="Авторизация", font=("Segoe UI", 20, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 12))
        self._логин, self._пароль = tk.StringVar(), tk.StringVar()
        self._запомнить = tk.BooleanVar(value=False)
        ttk.Label(рамка, text="Логин").grid(row=1, column=0, sticky="w")
        вводЛогина = ttk.Entry(рамка, textvariable=self._логин, width=34)
        вводЛогина.grid(row=2, column=0, pady=(0, 8))
        ttk.Label(рамка, text="Пароль").grid(row=3, column=0, sticky="w")
        вводПароля = ttk.Entry(рамка, textvariable=self._пароль, show="•", width=34)
        вводПароля.grid(row=4, column=0, pady=(0, 8))
        ttk.Checkbutton(рамка, text="Запомнить меня", variable=self._запомнить).grid(
            row=5, column=0, sticky="w")
        self._ошибка = ttk.Label(рамка, text="", foreground="#c0392b")
        self._ошибка.grid(row=6, column=0, sticky="w")
        ttk.Button(рамка, text="Войти", command=self._войти).grid(row=7, column=0, sticky="ew", pady=8)
        ссылка = ttk.Label(рамка, text="Восстановить доступ", foreground="#2a5db0", cursor="hand2")
        ссылка.grid(row=8, column=0)
        ссылка.bind("<Button-1>", lambda _: _заглушка())
        ttk.Label(рамка, text="Демо-вход: admin / admin  или  guard / guard",
                  foreground="#777").grid(row=9, column=0, pady=(12, 0))
        for поле in (вводЛогина, вводПароля):
            поле.bind("<Return>", lambda _: self._войти())
        вводЛогина.focus_set()

    def _войти(self) -> None:
        if not self._панель.войти(self._логин.get().strip(), self._пароль.get()):
            self._ошибка.config(text="Неверный логин или пароль")


class ЭкранГлавной(ttk.Frame):
    def __init__(self, родитель, панель):
        super().__init__(родитель, padding=16)
        репо = панель.репозиторий
        сегодня = date.today()
        события = репо.найтиСобытия(сегодня, сегодня)
        ttk.Label(self, text="Главная", font=ЗАГОЛОВОК).grid(row=0, column=0, columnspan=2, sticky="w")
        карточки = ttk.Frame(self)
        карточки.grid(row=1, column=0, columnspan=2, sticky="ew", pady=8)
        данные = (("Активных сотрудников", sum(с.активен for с in репо.получитьСотрудников())),
                  ("Активных пропусков", sum(п.активен for п in репо.получитьПропуска())),
                  ("Отказов за сутки", sum(е.результат == Решение.ОТКАЗ for е in события)),
                  ("Точек доступа", len(репо.получитьТочки())))
        for i, (заголовок, значение) in enumerate(данные):
            _карточка(карточки, заголовок, tk.StringVar(value=str(значение))).grid(
                row=0, column=i, padx=4, sticky="ew")
            карточки.columnconfigure(i, weight=1)
        ttk.Label(self, text="Последние события", font=("Segoe UI", 12, "bold")).grid(
            row=2, column=0, sticky="w")
        рамка, дерево = _таблица(self, (("время", "Время", 130), ("пропуск", "Пропуск", 90),
                                        ("точка", "Точка", 200), ("результат", "Результат", 110)))
        рамка.grid(row=3, column=0, sticky="nsew")
        for е in sorted(события, key=lambda x: x.время, reverse=True)[:8]:
            дерево.insert("", "end", values=(е.время.strftime("%d.%m.%Y %H:%M"),
                                             _номерПропуска(репо, е.кодПропуска),
                                             _названиеТочки(репо, е.кодТочки), е.результат.value))
        if панель.роль == "Администратор":
            действия = ttk.LabelFrame(self, text="Быстрые действия", padding=10)
            действия.grid(row=3, column=1, sticky="n", padx=(12, 0))
            ttk.Button(действия, text="Добавить сотрудника", command=_заглушка).pack(fill="x", pady=3)
            ttk.Button(действия, text="Выдать пропуск", command=_заглушка).pack(fill="x", pady=3)
            ttk.Button(действия, text="Назначить доступ", command=панель.показатьПрава).pack(fill="x", pady=3)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)


class ЭкранСотрудников(ttk.Frame):
    ВСЕ = "Все подразделения"

    def __init__(self, родитель, панель):
        super().__init__(родитель, padding=16)
        self._панель, self._репо = панель, панель.репозиторий
        ttk.Label(self, text="Сотрудники", font=ЗАГОЛОВОК).grid(row=0, column=0, columnspan=2, sticky="w")
        фильтры = ttk.Frame(self)
        фильтры.grid(row=1, column=0, columnspan=2, sticky="ew", pady=8)
        self._поиск = tk.StringVar()
        ttk.Entry(фильтры, textvariable=self._поиск, width=26).pack(side="left")
        self._подразделение = tk.StringVar(value=self.ВСЕ)
        список = ttk.Combobox(фильтры, textvariable=self._подразделение, state="readonly", width=24,
                              values=[self.ВСЕ] + sorted({с.подразделение for с in self._репо.получитьСотрудников()}))
        список.pack(side="left", padx=8)
        ttk.Button(фильтры, text="Добавить", command=_заглушка).pack(side="left", padx=2)
        ttk.Button(фильтры, text="Изменить", command=_заглушка).pack(side="left", padx=2)
        ttk.Button(фильтры, text="Деактивировать", command=self._деактивировать).pack(side="left", padx=2)
        рамка, self._дерево = _таблица(self, (("код", "Таб. №", 70), ("фио", "ФИО", 260),
                                              ("подр", "Подразделение", 170), ("статус", "Статус", 90)))
        рамка.grid(row=2, column=0, sticky="nsew")
        карточка = ttk.LabelFrame(self, text="Карточка сотрудника", padding=10)
        карточка.grid(row=2, column=1, sticky="n", padx=(12, 0))
        self._текстКарточки = tk.StringVar(value="Выберите сотрудника в списке")
        ttk.Label(карточка, textvariable=self._текстКарточки, justify="left", wraplength=220).pack(anchor="w")
        self._поиск.trace_add("write", lambda *_: self._обновить())
        список.bind("<<ComboboxSelected>>", lambda _: self._обновить())
        self._дерево.bind("<<TreeviewSelect>>", lambda _: self._показатьКарточку())
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self._обновить()

    def _обновить(self) -> None:
        _очистить(self._дерево)
        текст = self._поиск.get().strip().lower()
        for с in self._репо.получитьСотрудников():
            if текст and текст not in с.ФИО.lower():
                continue
            if self._подразделение.get() not in (self.ВСЕ, с.подразделение):
                continue
            self._дерево.insert("", "end", iid=str(с.код), values=(
                f"{с.код:06d}", с.ФИО, с.подразделение, "Активен" if с.активен else "Неактивен"))

    def _показатьКарточку(self) -> None:
        выбор = self._дерево.selection()
        с = self._репо.найтиСотрудника(int(выбор[0])) if выбор else None
        if с:
            self._текстКарточки.set(f"{с.ФИО}\nТаб. № {с.код:06d}\nПодразделение: {с.подразделение}\n"
                                    f"Статус: {'Активен' if с.активен else 'Неактивен'}")

    def _деактивировать(self) -> None:
        выбор = self._дерево.selection()
        if not выбор:
            messagebox.showwarning("Сотрудники", "Выберите сотрудника в списке.")
            return
        self._панель.деактивироватьСотрудника(int(выбор[0]))
        self._обновить()


class ЭкранПропусков(ttk.Frame):
    def __init__(self, родитель, панель):
        super().__init__(родитель, padding=16)
        self._панель, self._репо = панель, панель.репозиторий
        ttk.Label(self, text="Пропуска", font=ЗАГОЛОВОК).grid(row=0, column=0, columnspan=2, sticky="w")
        кнопки = ttk.Frame(self)
        кнопки.grid(row=1, column=0, columnspan=2, sticky="w", pady=8)
        ttk.Button(кнопки, text="Выдать", command=_заглушка).pack(side="left", padx=2)
        ttk.Button(кнопки, text="Заблокировать", command=self._заблокировать).pack(side="left", padx=2)
        ttk.Button(кнопки, text="Перевыпустить", command=_заглушка).pack(side="left", padx=2)
        рамка, self._дерево = _таблица(self, (("номер", "№ пропуска", 110), ("владелец", "Владелец", 280),
                                              ("статус", "Статус", 110)))
        рамка.grid(row=2, column=0, sticky="nsew")
        сведения = ttk.LabelFrame(self, text="Сведения о пропуске", padding=10)
        сведения.grid(row=2, column=1, sticky="n", padx=(12, 0))
        self._текст = tk.StringVar(value="Выберите пропуск в списке")
        ttk.Label(сведения, textvariable=self._текст, justify="left", wraplength=240).pack(anchor="w")
        self._дерево.bind("<<TreeviewSelect>>", lambda _: self._показатьСведения())
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self._обновить()

    def _обновить(self) -> None:
        _очистить(self._дерево)
        for п in self._репо.получитьПропуска():
            self._дерево.insert("", "end", iid=str(п.код), values=(
                п.номерКарты, _фиоПоПропуску(self._репо, п.код),
                "Действует" if п.активен else "Заблокирован"))

    def _показатьСведения(self) -> None:
        выбор = self._дерево.selection()
        п = self._репо.найтиПропуск(int(выбор[0])) if выбор else None
        if п:
            с = self._репо.найтиСотрудника(п.кодСотрудника)
            self._текст.set(f"№ пропуска: {п.номерКарты}\nВладелец: {с.ФИО if с else '—'}\n"
                            f"Подразделение: {с.подразделение if с else '—'}\n"
                            f"Статус: {'Действует' if п.активен else 'Заблокирован'}")

    def _заблокировать(self) -> None:
        выбор = self._дерево.selection()
        if not выбор:
            messagebox.showwarning("Пропуска", "Выберите пропуск в списке.")
            return
        self._панель.заблокироватьПропуск(int(выбор[0]))
        self._обновить()


class ЭкранПрав(ttk.Frame):
    def __init__(self, родитель, панель):
        super().__init__(родитель, padding=16)
        self._панель, self._репо = панель, панель.репозиторий
        self._сотрудники = self._репо.получитьСотрудников()
        self._помещения = self._репо.получитьПомещения()
        ttk.Label(self, text="Права доступа", font=ЗАГОЛОВОК).grid(row=0, column=0, columnspan=2, sticky="w")
        форма = ttk.LabelFrame(self, text="Назначение", padding=10)
        форма.grid(row=1, column=0, sticky="nw", pady=8)
        ttk.Label(форма, text="Сотрудник").grid(row=0, column=0, sticky="w")
        self._выборСотрудника = ttk.Combobox(форма, state="readonly", width=38,
                                             values=[f"{с.код:06d} — {с.ФИО}" for с in self._сотрудники])
        self._выборСотрудника.grid(row=0, column=1, pady=2, padx=6)
        ttk.Label(форма, text="Помещение").grid(row=1, column=0, sticky="w")
        self._выборПомещения = ttk.Combobox(форма, state="readonly", width=38,
                                            values=[п.название for п in self._помещения])
        self._выборПомещения.grid(row=1, column=1, pady=2, padx=6)
        ttk.Label(форма, text="Действует до").grid(row=2, column=0, sticky="w")
        self._срок = tk.StringVar(value=(date.today() + timedelta(days=365)).strftime(ФОРМАТ_ДАТЫ))
        ttk.Entry(форма, textvariable=self._срок, width=14).grid(row=2, column=1, sticky="w", pady=2, padx=6)
        кнопки = ttk.Frame(форма)
        кнопки.grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(кнопки, text="Назначить", command=self._назначить).pack(side="left", padx=2)
        ttk.Button(кнопки, text="Отозвать выбранное", command=self._отозвать).pack(side="left", padx=2)
        сводка = ttk.LabelFrame(self, text="Сводка", padding=10)
        сводка.grid(row=1, column=1, sticky="ne", padx=(12, 0), pady=8)
        self._активных, self._истекающих, self._истёкших = (tk.StringVar() for _ in range(3))
        for название, переменная in (("Активных прав", self._активных),
                                     ("Истекают в течение 30 дней", self._истекающих),
                                     ("Истёкших", self._истёкших)):
            ttk.Label(сводка, text=название).pack(anchor="w")
            ttk.Label(сводка, textvariable=переменная, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        рамка, self._дерево = _таблица(self, (("сотрудник", "Сотрудник", 230), ("помещение", "Помещение", 200),
                                              ("до", "Действует до", 110), ("статус", "Статус", 90)))
        рамка.grid(row=2, column=0, columnspan=2, sticky="nsew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self._обновить()

    @staticmethod
    def _статус(до: date) -> str:
        осталось = (до - date.today()).days
        return "Истекло" if осталось < 0 else "Истекает" if осталось <= 30 else "Активно"

    def _обновить(self) -> None:
        _очистить(self._дерево)
        счёт = {"Активно": 0, "Истекает": 0, "Истекло": 0}
        помещения = {п.код: п.название for п in self._помещения}
        for р in self._репо.получитьРазрешения():
            статус = self._статус(р.действуетДо)
            счёт[статус] += 1
            сотрудник = self._репо.найтиСотрудника(р.кодСотрудника)
            self._дерево.insert("", "end", iid=str(р.код), values=(
                сотрудник.ФИО if сотрудник else "—", помещения.get(р.кодПомещения, "—"),
                р.действуетДо.strftime(ФОРМАТ_ДАТЫ), статус))
        self._активных.set(str(счёт["Активно"] + счёт["Истекает"]))
        self._истекающих.set(str(счёт["Истекает"]))
        self._истёкших.set(str(счёт["Истекло"]))

    def _назначить(self) -> None:
        иС, иП = self._выборСотрудника.current(), self._выборПомещения.current()
        if иС < 0 or иП < 0:
            messagebox.showwarning("Права доступа", "Выберите сотрудника и помещение.")
            return
        try:
            срок = разобратьДату(self._срок.get())
        except ValueError:
            messagebox.showerror("Права доступа", "Введите дату в формате ДД.ММ.ГГГГ.")
            return
        try:
            self._панель.сохранитьРазрешение(self._сотрудники[иС].код, self._помещения[иП].код, срок)
        except ValueError as ошибка:
            messagebox.showerror("Права доступа", str(ошибка))
            return
        self._обновить()

    def _отозвать(self) -> None:
        выбор = self._дерево.selection()
        if not выбор:
            messagebox.showwarning("Права доступа", "Выберите право в таблице.")
            return
        self._панель.отозватьРазрешение(int(выбор[0]))
        self._обновить()


class ЭкранЖурнала(ttk.Frame):
    def __init__(self, родитель, панель):
        super().__init__(родитель, padding=16)
        self._репо = панель.репозиторий
        self._точки = self._репо.получитьТочки()
        ttk.Label(self, text="Журнал событий", font=ЗАГОЛОВОК).grid(row=0, column=0, columnspan=2, sticky="w")
        фильтры = ttk.LabelFrame(self, text="Фильтры", padding=8)
        фильтры.grid(row=1, column=0, columnspan=2, sticky="ew", pady=8)
        сегодня = date.today()
        self._с = tk.StringVar(value=(сегодня - timedelta(days=30)).strftime(ФОРМАТ_ДАТЫ))
        self._по = tk.StringVar(value=сегодня.strftime(ФОРМАТ_ДАТЫ))
        ttk.Label(фильтры, text="С").pack(side="left")
        ttk.Entry(фильтры, textvariable=self._с, width=11).pack(side="left", padx=(2, 8))
        ttk.Label(фильтры, text="По").pack(side="left")
        ttk.Entry(фильтры, textvariable=self._по, width=11).pack(side="left", padx=(2, 8))
        self._выборТочки = ttk.Combobox(фильтры, state="readonly", width=22,
                                        values=["Все точки доступа"] + [т.название for т in self._точки])
        self._выборТочки.current(0)
        self._выборТочки.pack(side="left", padx=4)
        self._выборРезультата = ttk.Combobox(фильтры, state="readonly", width=16,
                                             values=["Все результаты", Решение.РАЗРЕШЕНО.value, Решение.ОТКАЗ.value])
        self._выборРезультата.current(0)
        self._выборРезультата.pack(side="left", padx=4)
        ttk.Button(фильтры, text="Применить", command=self._применить).pack(side="left", padx=8)
        рамка, self._дерево = _таблица(self, (("время", "Время", 125), ("пропуск", "Пропуск", 80),
                                              ("сотрудник", "Сотрудник", 200), ("точка", "Точка", 160),
                                              ("результат", "Результат", 90), ("причина", "Причина", 200)))
        рамка.grid(row=2, column=0, sticky="nsew")
        self._дерево.tag_configure("отказ", foreground="#c0392b")
        итоги = ttk.LabelFrame(self, text="За период", padding=10)
        итоги.grid(row=2, column=1, sticky="n", padx=(12, 0))
        self._разрешено, self._отказов = tk.StringVar(), tk.StringVar()
        ttk.Label(итоги, text="Разрешённых").pack(anchor="w")
        ttk.Label(итоги, textvariable=self._разрешено, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        ttk.Label(итоги, text="Отказов").pack(anchor="w")
        ttk.Label(итоги, textvariable=self._отказов, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self._применить()

    def _применить(self) -> None:
        try:
            с, по = разобратьДату(self._с.get()), разобратьДату(self._по.get())
        except ValueError:
            messagebox.showerror("Журнал событий", "Введите даты в формате ДД.ММ.ГГГГ.")
            return
        индексТочки = self._выборТочки.current()
        результат = self._выборРезультата.get()
        события = self._репо.найтиСобытия(с, по)
        if индексТочки > 0:
            события = [е for е in события if е.кодТочки == self._точки[индексТочки - 1].код]
        if результат in (Решение.РАЗРЕШЕНО.value, Решение.ОТКАЗ.value):
            события = [е for е in события if е.результат.value == результат]
        _очистить(self._дерево)
        for е in reversed(события):
            self._дерево.insert("", "end", values=_строкаСобытия(self._репо, е),
                                tags=("отказ",) if е.результат == Решение.ОТКАЗ else ())
        self._разрешено.set(str(sum(е.результат == Решение.РАЗРЕШЕНО for е in события)))
        self._отказов.set(str(sum(е.результат == Решение.ОТКАЗ for е in события)))
