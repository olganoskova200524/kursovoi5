from __future__ import annotations
from typing import Dict, Any

import psycopg2

from .config import settings
from .api_hh import HHClient
from .normalize import normalize_vacancy

UPSERT_VACANCY_SQL = """
INSERT INTO vacancies (
    hh_id, company_id, title, salary_from, salary_to, currency, url, published_at, area_name
) VALUES (
    %(vacancy_hh_id)s,
    (SELECT company_id FROM companies WHERE hh_id = %(employer_hh_id)s),
    %(title)s, %(salary_from)s, %(salary_to)s, %(currency)s, %(url)s, %(published_at)s, %(area_name)s
)
ON CONFLICT (hh_id) DO UPDATE SET
    title = EXCLUDED.title,
    salary_from = EXCLUDED.salary_from,
    salary_to = EXCLUDED.salary_to,
    currency = EXCLUDED.currency,
    url = EXCLUDED.url,
    published_at = EXCLUDED.published_at,
    area_name = EXCLUDED.area_name;
"""

SELECT_COMPANY_IDS = "SELECT hh_id FROM companies ORDER BY name;"

def load_company_vacancies(employer_hh_id: int, max_pages: int | None = None) -> int:
    """
    Тянет вакансии одной компании и пишет/обновляет их в БД. Возвращает число обработанных вакансий.
    """
    client = HHClient()
    inserted = 0
    with psycopg2.connect(settings.dsn) as conn, conn.cursor() as cur:
        for raw in client.iter_company_vacancies(employer_hh_id, max_pages=max_pages or settings.hh_max_pages):
            dto: Dict[str, Any] = normalize_vacancy(raw, employer_hh_id)
            cur.execute(UPSERT_VACANCY_SQL, dto)
            inserted += 1
    return inserted

def load_all_companies(max_pages: int | None = None) -> int:
    """
    Бежит по всем hh_id из таблицы companies.
    """
    total = 0
    with psycopg2.connect(settings.dsn) as conn, conn.cursor() as cur:
        cur.execute(SELECT_COMPANY_IDS)
        ids = [row[0] for row in cur.fetchall()]
    for hh_id in ids:
        total += load_company_vacancies(hh_id, max_pages=max_pages)
    return total

