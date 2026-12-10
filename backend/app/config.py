import os
import sys
from urllib.parse import urlparse


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        print("FATAL ERROR: DATABASE_URL is missing. Set it in your environment or .env file.", file=sys.stderr)
        sys.exit(1)

    parsed = urlparse(url)
    if parsed.scheme not in {"postgresql", "postgresql+psycopg2"} or not parsed.hostname or not parsed.path.lstrip("/"):
        print(
            f"FATAL ERROR: DATABASE_URL is malformed ('{url}'). "
            "Expected format: postgresql://user:password@host:5432/dbname",
            file=sys.stderr,
        )
        sys.exit(1)

    return url