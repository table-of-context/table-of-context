"""PostgreSQL catalogue resets; the legacy filename preserves existing test imports."""

from sqlalchemy import Connection, text

from app.core.database.base import Base


def clear_test_database(connection: Connection) -> None:
    # Partial catalogue resets leave dangling owners and corrupt later migration tests.
    if connection.dialect.name != "postgresql" or not (
        connection.engine.url.database or ""
    ).endswith("_test"):
        raise RuntimeError(
            "Catalogue resets require an isolated PostgreSQL *_test database"
        )
    schema = connection.exec_driver_sql("SELECT current_schema()").scalar_one()
    if (
        not schema.startswith("table_of_context_fixture_")
        or len(schema) != len("table_of_context_fixture_") + 32
    ):
        raise RuntimeError("Catalogue resets require a fixture-owned unique schema")
    # One atomic reset handles cycles without disabling foreign keys or immutable-history guards.
    quote = connection.dialect.identifier_preparer.quote_identifier
    tables = [
        f"{quote(schema)}.{quote(table.name)}"
        for table in Base.metadata.tables.values()
        if table.name != "agent_generation_capacity"
    ]
    # Resetting every table and sequence is fixture DDL, like dropping the schema.
    # Preserve stricter application limits for subsequent calls on this connection.
    previous = connection.scalar(text("SHOW statement_timeout"))
    connection.execute(text("SET LOCAL statement_timeout = '30s'"))
    connection.exec_driver_sql("TRUNCATE " + ", ".join(tables) + " RESTART IDENTITY")
    # A failed TRUNCATE aborts the transaction and rolls back SET LOCAL.
    connection.execute(
        text("SELECT set_config('statement_timeout', :previous, true)"),
        {"previous": previous},
    )
