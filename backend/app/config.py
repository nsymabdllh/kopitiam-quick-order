import os
import sys
from urllib.parse import urlparse


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        raise ValueError(
            "DATABASE_URL is missing. Set it in your environment or .env file."
        )

    parsed = urlparse(url)
    if (
        parsed.scheme not in {"postgresql", "postgresql+psycopg2"}
        or not parsed.hostname
        or not parsed.path.lstrip("/")
    ):
        raise ValueError(
            f"DATABASE_URL is malformed ('{url}'). "
            "Expected format: postgresql://user:password@host:5432/dbname"
        )

    return url