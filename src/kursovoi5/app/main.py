from __future__ import annotations
import argparse

from .config import settings
from .db_create import create_database_if_not_exists, create_schema, seed_companies
from .data_load import load_all_companies
from .db_manager import DBManager


# ---------------- Команды CLI ----------------

def cmd_init_db(_: argparse.Namespace) -> None:
    create_database_if_not_exists(settings.db)
    create_schema()
    seed_companies()
    print("OK: база и таблицы готовы, 10 компаний загружены.")


def cmd_fetch(args: argparse.Namespace) -> None:
    pages = args.pages or settings.hh_max_pages
    total = load_all_companies(max_pages=pages)
    print(f"Загружено/обновлено вакансий: {total} (по {pages} стр./компанию)")


def cmd_menu(_: argparse.Namespace) -> None:
    db = DBManager()
    while True:
        print("""
[1] Компании и число вакансий
[2] Все вакансии (компания | вакансия | зарплата | URL)
[3] Средняя зарплата (RUR)
[4] Вакансии выше средней (RUR)
[5] Поиск по ключевому слову в названии
[0] Выход
""")
        choice = input("Ваш выбор: ").strip()

        if choice == "1":
            rows = db.get_companies_and_vacancies_count()
            for name, cnt in rows:
                print(f"{name}: {cnt}")

        elif choice == "2":
            rows = db.get_all_vacancies()
            for name, title, s_from, s_to, cur, url in rows:
                if s_from and s_to:
                    salary = f"{s_from}-{s_to} {cur}"
                elif s_from:
                    salary = f"от {s_from} {cur}"
                elif s_to:
                    salary = f"до {s_to} {cur}"
                else:
                    salary = "нет данных"
                print(f"{name} | {title} | {salary} | {url}")

        elif choice == "3":
            avg = db.get_avg_salary()
            print(f"Средняя зарплата (RUR): {avg:.2f}" if avg else "Недостаточно данных")

        elif choice == "4":
            rows = db.get_vacancies_with_higher_salary()
            for name, title, sal, url in rows:
                print(f"{sal:.0f} RUR | {name} — {title} | {url}")

        elif choice == "5":
            kw = input("Ключевое слово: ").strip()
            rows = db.get_vacancies_with_keyword(kw)
            for name, title, url in rows:
                print(f"{name} | {title} | {url}")

        elif choice == "0":
            print("Пока!")
            break
        else:
            print("Неверный выбор. Повторите.")


# ---------------- Точка входа ----------------

def main() -> None:
    parser = argparse.ArgumentParser(description="HH.ru → PostgreSQL: загрузка и отчёты")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init-db", help="создать БД, таблицы и загрузить 10 компаний")
    p_init.set_defaults(func=cmd_init_db)

    p_fetch = sub.add_parser("fetch", help="загрузить вакансии по всем компаниям")
    p_fetch.add_argument("--pages", type=int, help="сколько страниц на компанию тянуть (по умолчанию из .env)")
    p_fetch.set_defaults(func=cmd_fetch)

    p_menu = sub.add_parser("menu", help="текстовое меню запросов к БД")
    p_menu.set_defaults(func=cmd_menu)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
