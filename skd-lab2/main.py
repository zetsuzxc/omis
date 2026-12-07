import argparse
import logging

from skd.app import Application


def main() -> None:
    parser = argparse.ArgumentParser(description="СКД предприятия (ЛР2, вариант 22)")
    parser.add_argument("--base", action="store_true", help="только базовая версия, без трёх направлений развития")
    parser.add_argument("--check", choices=("card", "biometric"), default="card",
                        help="способ проверки личности (направление 1)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    Application(args.base, args.check).run()


if __name__ == "__main__":
    main()
