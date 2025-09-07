from __future__ import annotations

import time
import random
from typing import Iterator, Dict, Any, Optional

import requests

from .config import settings

BASE_URL = "https://api.hh.ru"


class HHClient:
    """
    Клиент публичного API hh.ru.
    Отвечает только за HTTP-вызовы и пагинацию. НИКАКОЙ работы с БД здесь нет.
    """

    def __init__(self, user_agent: str = "kursovoi5/1.0 (+https://example.com)") -> None:
        # Открываем сессию requests, чтобы переиспользовать подключение и заголовки.
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": user_agent})

    def _sleep_backoff(self, attempt: int) -> None:
        """
        Маленькая пауза между запросами + экспоненциальный бэкофф на повторных попытках.
        attempt: 0,1,2...
        """
        base = settings.request_sleep_ms / 1000  # из .env, например 0.25 сек
        # jitter, чтобы не долбиться синхронно: случайная маленькая добавка
        time.sleep(base + (2 ** attempt) * 0.1 + random.random() * 0.05)

    def _get(self, path: str, params: Optional[dict] = None) -> Dict[str, Any]:
        """
        Универсальный GET c 3 попытками при 429/5xx.
        Возвращает JSON (dict). Если непоправимая ошибка — поднимает исключение.
        """
        url = f"{BASE_URL}{path}"
        for attempt in range(3):
            resp = self.s.get(url, params=params, timeout=20)
            if resp.status_code == 200:
                return resp.json()
            # лимит или временная недоступность — подождём и повторим
            if resp.status_code in (429, 500, 502, 503, 504):
                self._sleep_backoff(attempt)
                continue
            # прочие ошибки считаем фатальными
            resp.raise_for_status()
        # финальная попытка (чтобы получить нормальный текст ошибки, если всё плохо)
        resp = self.s.get(url, params=params, timeout=20)
        resp.raise_for_status()
        return resp.json()

    # ---------- ПУБЛИЧНЫЕ МЕТОДЫ ----------

    def search_vacancies_page(
        self, employer_id: int, page: int = 0, per_page: int = 50
    ) -> Dict[str, Any]:
        """
        Возвращает СЫРУЮ страницу поиска вакансий по employer_id.
        Ничего не нормализуем, просто отдаём JSON от hh.ru.
        """
        params = {
            "employer_id": employer_id,
            "page": page,
            "per_page": per_page,   # hh по умолчанию ~20; 50 обычно тоже ок
            # "only_with_salary": "false"  # берём все вакансии, не фильтруем
        }
        data = self._get("/vacancies", params=params)
        return data

    def iter_company_vacancies(
        self, employer_id: int, max_pages: int | None = None
    ) -> Iterator[Dict[str, Any]]:
        """
        Итерируется по ВСЕМ вакансиям компании (постранично),
        скрывая пагинацию. На выходе — отдельные объекты вакансий (dict).
        max_pages — ограничение страниц (из .env можно взять settings.hh_max_pages).
        """
        page = 0
        while True:
            if max_pages is not None and page >= max_pages:
                return
            data = self.search_vacancies_page(employer_id=employer_id, page=page)
            items = data.get("items", [])
            if not items:
                return
            for it in items:
                yield it
            page += 1
