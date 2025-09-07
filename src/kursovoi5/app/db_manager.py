from __future__ import annotations
from typing import List, Tuple, Optional

import psycopg2
from .config import settings


class DBManager:
    """
    Обёртка для READ-запросов по заданию. Никаких INSERT/UPDATE здесь нет.
    """

    def __init__(self) -> None:
        self._dsn = settings.dsn

    def _query(self, sql: str, params: tuple | None = None) -> list[tuple]:
        with psycopg2.connect(self._dsn) as conn, conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()

    # 1) Компании и число вакансий
    def get_companies_and_vacancies_count(self) -> List[Tuple[str, int]]:
        sql = (
            "SELECT c.name, COUNT(v.vacancy_id) AS vacancies_count "
            "FROM companies c "
            "LEFT JOIN vacancies v ON v.company_id = c.company_id "
            "GROUP BY c.company_id, c.name "
            "ORDER BY vacancies_count DESC, c.name;"
        )
        return self._query(sql)

    # 2) Все вакансии: компания, вакансия, зарплата, ссылка
    def get_all_vacancies(self) -> List[Tuple[str, str, Optional[int], Optional[int], Optional[str], str]]:
        sql = (
            "SELECT c.name, v.title, v.salary_from, v.salary_to, v.currency, v.url "
            "FROM vacancies v "
            "JOIN companies c ON c.company_id = v.company_id "
            "ORDER BY c.name, v.published_at DESC NULLS LAST;"
        )
        return self._query(sql)

    # 3) Средняя зарплата по вакансиям (считаем только RUR и только там, где есть хотя бы одно значение)
    def get_avg_salary(self) -> Optional[float]:
        sql = (
            "SELECT AVG( CASE "
            "  WHEN salary_from IS NOT NULL AND salary_to IS NOT NULL THEN (salary_from + salary_to)/2.0 "
            "  WHEN salary_from IS NOT NULL THEN salary_from::float "
            "  WHEN salary_to IS NOT NULL THEN salary_to::float "
            "  ELSE NULL END ) "
            "FROM vacancies WHERE currency = 'RUR';"
        )
        rows = self._query(sql)
        return rows[0][0] if rows else None

    # 4) Вакансии с зарплатой выше средней (по RUR)
    def get_vacancies_with_higher_salary(self) -> List[Tuple[str, str, float, str]]:
        sql = (
            "WITH avg_salary AS ("
            "  SELECT AVG( CASE "
            "    WHEN salary_from IS NOT NULL AND salary_to IS NOT NULL THEN (salary_from + salary_to)/2.0 "
            "    WHEN salary_from IS NOT NULL THEN salary_from::float "
            "    WHEN salary_to IS NOT NULL THEN salary_to::float "
            "    ELSE NULL END ) AS avg_val "
            "  FROM vacancies WHERE currency = 'RUR'"
            ") "
            "SELECT c.name, v.title, "
            "  COALESCE((v.salary_from + v.salary_to)/2.0, v.salary_from::float, v.salary_to::float) AS salary_mid, "
            "  v.url "
            "FROM vacancies v "
            "JOIN companies c ON c.company_id = v.company_id, avg_salary a "
            "WHERE v.currency = 'RUR' "
            "  AND COALESCE((v.salary_from + v.salary_to)/2.0, v.salary_from::float, v.salary_to::float) > a.avg_val "
            "ORDER BY salary_mid DESC NULLS LAST;"
        )
        return self._query(sql)

    # 5) Поиск по ключевому слову в названии вакансии (регистронезависимо)
    def get_vacancies_with_keyword(self, keyword: str) -> List[Tuple[str, str, str]]:
        sql = (
            "SELECT c.name, v.title, v.url "
            "FROM vacancies v "
            "JOIN companies c ON c.company_id = v.company_id "
            "WHERE v.title ILIKE %s "
            "ORDER BY v.published_at DESC NULLS LAST;"
        )
        return self._query(sql, (f"%{keyword}%",))
