"""Separating Asset reads preserves existing application access and agent identities."""

import pytest
from alembic import command
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.external_agents.model import ExternalAgent, ExternalApplication


def test_fresh_registrations_only_receive_explicit_grants(
    migration_catalogue,
):
    engine, config = migration_catalogue
    with Session(engine) as db, db.begin():
        application = ExternalApplication(
            name="Existing publisher",
            description="Legacy registration",
            permissions=[
                "data_product_get",
                "data_product_publish",
                "catalog_scan_submit",
            ],
            enabled=True,
        )
        agent = ExternalAgent(
            name="Existing agent",
            description="Agent",
            permissions=["data_product_get"],
            enabled=True,
        )
        db.add_all([application, agent])
    command.upgrade(config, "head")
    # Reapplying head must not grant implicit Asset reads to an existing application.
    with Session(engine) as db:
        application = db.scalars(select(ExternalApplication)).one()
        assert set(application.permissions) == {
            "data_product_get",
            "data_product_publish",
            "catalog_scan_submit",
        }
        assert db.scalars(select(ExternalAgent)).one().permissions == [
            "data_product_get"
        ]
    with pytest.raises(RuntimeError, match="Cannot downgrade the baseline"):
        command.downgrade(config, "pg_0004_database_protections")
