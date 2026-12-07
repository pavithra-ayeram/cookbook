"""Runs before the migrations on every start (see startCommand in render.yaml).

1. Waits until the database accepts connections (a fresh managed database can take a minute).
2. Protects against a database that still holds the tables of the *old* CookBook version
   (created without Alembic). Those would make the first migration fail, so we either stop
   with a clear message, or - only when you explicitly opt in with RESET_LEGACY_SCHEMA=true -
   drop the old tables once. Nothing is ever dropped if the Alembic bookkeeping table exists.
"""
import os
import sys
import time

from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError

from .database import engine

# Children first, so foreign keys never block a drop.
LEGACY_TABLES = ["recipe_ingredient", "recipe_ingredients", "recipes", "ingredients", "users"]


def wait_for_database(attempts: int = 12, delay: int = 5) -> None:
    for attempt in range(1, attempts + 1):
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return
        except OperationalError as error:
            print(f"Database not ready (attempt {attempt}/{attempts}): {type(error).__name__}", flush=True)
            if attempt == attempts:
                raise
            time.sleep(delay)


def drop_legacy_tables(existing: set) -> None:
    dialect = engine.dialect.name
    quote = engine.dialect.identifier_preparer.quote
    with engine.begin() as connection:
        if dialect == "mysql":
            connection.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        for table in LEGACY_TABLES:
            if table in existing:
                suffix = " CASCADE" if dialect == "postgresql" else ""
                connection.execute(text(f"DROP TABLE IF EXISTS {quote(table)}{suffix}"))
        if dialect == "mysql":
            connection.execute(text("SET FOREIGN_KEY_CHECKS=1"))


def main() -> int:
    wait_for_database()
    existing = set(inspect(engine).get_table_names())
    legacy = existing & set(LEGACY_TABLES)

    if "alembic_version" in existing or not legacy:
        return 0  # fresh database, or already managed by Alembic

    if os.getenv("RESET_LEGACY_SCHEMA", "").strip().lower() != "true":
        print(
            "\nThis database already contains tables from an older version of the app "
            f"({', '.join(sorted(legacy))}) that Alembic did not create.\n"
            "Either point DATABASE_URL at an empty database, or set the environment variable\n"
            "RESET_LEGACY_SCHEMA=true for ONE deploy to DELETE those old tables and start fresh.\n",
            flush=True,
        )
        return 1

    print(f"RESET_LEGACY_SCHEMA=true: dropping old tables: {', '.join(sorted(legacy))}", flush=True)
    drop_legacy_tables(existing)
    return 0


if __name__ == "__main__":
    sys.exit(main())
