from __future__ import annotations
from typing import Any, Dict, Optional, Tuple

def _extract_salary(raw_salary: Optional[Dict[str, Any]]) -> Tuple[Optional[int], Optional[int], Optional[str]]:
    if not raw_salary:
        return None, None, None
    return raw_salary.get("from"), raw_salary.get("to"), raw_salary.get("currency")

def normalize_vacancy(raw: Dict[str, Any], employer_hh_id: int) -> Dict[str, Any]:
    """
    Преобразует сырую вакансию HH в DTO для вставки в БД.
    Ничего не округляем и не конвертируем валюту.
    """
    salary_from, salary_to, currency = _extract_salary(raw.get("salary"))

    return {
        "vacancy_hh_id": int(raw["id"]),
        "employer_hh_id": employer_hh_id,
        "title": raw.get("name"),
        "salary_from": salary_from,
        "salary_to": salary_to,
        "currency": currency,
        "url": raw.get("alternate_url"),
        "published_at": raw.get("published_at"),
        "area_name": (raw.get("area") or {}).get("name"),
    }
