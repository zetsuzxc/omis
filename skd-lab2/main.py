"""Запуск: python main.py [--base] [--check card|biometric]"""
import argparse
import logging

from skd.app import Приложение


def main() -> None:
    разбор = argparse.ArgumentParser(description="СКД предприятия (ЛР2, вариант 22)")
    разбор.add_argument("--base", action="store_true", help="только базовая версия, без трёх направлений развития")
    разбор.add_argument("--check", choices=("card", "biometric"), default="card",
                        help="способ проверки личности (направление 1)")
    параметры = разбор.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    Приложение(параметры.base, {"card": "карта", "biometric": "биометрия"}[параметры.check]).запустить()


if __name__ == "__main__":
    main()
