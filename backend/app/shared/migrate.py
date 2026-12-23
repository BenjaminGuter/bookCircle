"""Versionierte PostgreSQL-Migrationen für eine bereits initialisierte BookCircle-Datenbank."""

import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import Connection

from app.shared.database import DATABASE_URL

MIGRATIONS = Path(__file__).resolve().parents[3] / "db" / "migrations"


def migrate(connection: Connection, directory: Path = MIGRATIONS) -> list[str]:
    # Sperre gilt bis zum Ende der Transaktion, auch beim ersten Anlegen des Registers.
    connection.exec_driver_sql("SELECT pg_advisory_xact_lock(731492014)")
    connection.exec_driver_sql("""
        CREATE TABLE IF NOT EXISTS public.bookcircle_migrations (
            version text PRIMARY KEY,
            applied_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    applied = set(connection.exec_driver_sql("SELECT version FROM public.bookcircle_migrations").scalars())
    pending = []
    for path in sorted(directory.glob("*.sql")):
        if path.name in applied:
            continue
        connection.exec_driver_sql(path.read_text(encoding="utf-8"), execution_options={"no_parameters": True})
        connection.exec_driver_sql(
            "INSERT INTO public.bookcircle_migrations (version) VALUES (%s)", (path.name,)
        )
        pending.append(path.name)
    return pending


def main() -> None:
    engine = create_engine(os.getenv("BOOKCIRCLE_MIGRATION_DATABASE_URL") or DATABASE_URL)
    try:
        with engine.begin() as connection:
            applied = migrate(connection)
    finally:
        engine.dispose()
    print("Angewendet: " + ", ".join(applied) if applied else "Keine offenen Migrationen.")


if __name__ == "__main__":
    main()
