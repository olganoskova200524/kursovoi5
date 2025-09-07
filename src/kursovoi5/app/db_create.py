from __future__ import annotations

import json
from pathlib import Path

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

from .config import settings

# ---------- 1) SQL-схема (идемпотентная) ----------
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS companies (
    company_id SERIAL PRIMARY KEY,
    hh_id      INTEGER UNIQUE NOT NULL,
    name       VARCHAR(255) NOT NULL,
    url        TEXT
);

CREATE TABLE IF NOT EXISTS vacancies (
    vacancy_id   SERIAL PRIMARY KEY,
    hh_id        INTEGER UNIQUE NOT NULL,
    company_id   INTEGER NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    title        VARCHAR(255) NOT NULL,
    salary_from  INTEGER,
    salary_to    INTEGER,
    currency     VARCHAR(10),
    url          TEXT NOT NULL,
    published_at TIMESTAMPTZ,
    area_name    VARCHAR(255)
);
"""

# ---------- 2) SQL для загрузки компаний (UPSERT по hh_id) ----------
INSERT_COMPANY_SQL = """
INSERT INTO companies (hh_id, name, url)
VALUES (%s, %s, %s)
ON CONFLICT (hh_id) DO UPDATE
SET name = EXCLUDED.name,
    url  = EXCLUDED.url;
"""

# ---------- 3) Создание БД, если её нет ----------
def create_database_if_not_exists(dbname: str) -> None:
    """
    Подключаемся к системной БД 'postgres' и создаём целевую БД, если её нет.
    Требуются права на CREATE DATABASE у текущего пользователя.
    """
    sys_dsn = settings.dsn.replace(f"dbname={settings.db}", "dbname=postgres")
    with psycopg2.connect(sys_dsn) as conn:
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (dbname,))
            if cur.fetchone():
                return
            cur.execute(f"CREATE DATABASE {dbname}")

# ---------- 4) Создание таблиц ----------
def create_schema() -> None:
    with psycopg2.connect(settings.dsn) as conn, conn.cursor() as cur:
        cur.execute(SCHEMA_SQL)

# ---------- 5) Загрузка 10 компаний из seed-файла ----------
def seed_companies(seed_path: Path = Path("companies_seed.json")) -> None:
    data = json.loads(seed_path.read_text(encoding="utf-8"))
    with psycopg2.connect(settings.dsn) as conn, conn.cursor() as cur:
        for rec in data:
            cur.execute(INSERT_COMPANY_SQL, (rec["hh_id"], rec["name"], rec.get("url")))

# ---------- 6) Точка запуска модуля ----------
if __name__ == "__main__":
    print("→ Создаю БД (если нет)…")
    create_database_if_not_exists(settings.db)
    print("→ Создаю таблицы…")
    create_schema()
    print("→ Загружаю компании (seed)…")
    seed_companies()
    print("Готово: база и таблицы созданы, компании загружены.")
