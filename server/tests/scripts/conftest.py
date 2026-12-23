"""Opt-in baseline for tests that consume, rather than exercise, the reference seed."""

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session


@pytest.fixture(scope="module")
def reference_catalogue(mysql_catalogue) -> Engine:
    """Commit once in a module-owned schema. Consumers roll back each scenario."""
    from scripts.seed_reference_data import seed

    isolated, _ = mysql_catalogue
    with Session(isolated, autoflush=False, expire_on_commit=False) as db:
        seed(db)
    return isolated
