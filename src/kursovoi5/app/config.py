from __future__ import annotations
import os
from dataclasses import dataclass
from dotenv import load_dotenv

# Загружаем данные из файла .env
load_dotenv()


@dataclass(frozen=True)
class Settings:
    host: str = os.getenv("POSTGRES_HOST", "localhost")
    port: int = int(os.getenv("POSTGRES_PORT", "5432"))
    user: str = os.getenv("POSTGRES_USER", "postgres")
    password: str = os.getenv("POSTGRES_PASSWORD", "postgres")
    db: str = os.getenv("POSTGRES_DB", "hh_vacancies")
    hh_max_pages: int = int(os.getenv("HH_MAX_PAGES_PER_COMPANY", "5"))
    request_sleep_ms: int = int(os.getenv("REQUEST_SLEEP_MS", "250"))

    @property
    def dsn(self) -> str:
        """
        Возвращает DSN строку для psycopg2
        """
        return (
            f"host={self.host} port={self.port} dbname={self.db} "
            f"user={self.user} password={self.password}"
        )


settings = Settings()
