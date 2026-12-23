"""Give each live HTTP workflow a fresh PostgreSQL catalogue and clean it up."""

from collections.abc import Iterator
from contextlib import contextmanager
from uuid import uuid4

import psycopg
from psycopg import sql

from app.core.config import DATABASE_URL


@contextmanager
def catalogue(seed: bool = False) -> Iterator[str]:
    # Never accept a cleanup target from the caller. Only drop databases we created.
    url = DATABASE_URL
    database = url.database or ""
    if url.host not in ("127.0.0.1", "localhost", "::1") or not database.endswith(
        "_demo_test"
    ):
        raise ValueError(
            "DB_NAME must identify a local, migrated and seeded _demo_test template"
        )
    name = f"toc_http_{uuid4().hex}_demo_test"
    with psycopg.connect(
        host=url.host,
        port=url.port,
        user=url.username,
        password=url.password,
        dbname="postgres",
        autocommit=True,
    ) as db:
        target = sql.Identifier(name)
        template = sql.Identifier(database if seed else "template0")
        db.execute(sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(target, template))
        try:
            yield name
        finally:
            db.execute(sql.SQL("DROP DATABASE {}").format(target))
