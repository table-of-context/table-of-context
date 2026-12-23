"""Publisher provenance extends retained history without changing grants or discarding superseded evidence."""

import pytest
from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.audit.service import set_audit_actor
from app.domains.model import Domain
from app.external_agents.model import ExternalAgent, ExternalApplication
from app.glossaries.model import Glossary
from app.users.model import User


def test_baseline_preserves_publishers_and_grants_and_protects_history(
    migration_catalogue,
):
    engine, config = migration_catalogue
    with Session(engine) as db, db.begin():
        human = User(username="retained-publisher", password="unused", email="")
        db.add(human)
        db.flush()
        set_audit_actor(db, human)
        domain = Domain(name="Vocabulary", description="", functional_owner_id=human.id)
        db.add(domain)
        db.flush()
        glossary = Glossary(
            name="Vocabulary",
            description="",
            domain_id=domain.id,
            glossary_owner_id=human.id,
        )
        agent = ExternalAgent(
            name="Agent",
            description="",
            domain_id=domain.id,
            domain_role="reader",
            permissions=["glossary_get_context"],
            enabled=True,
        )
        application = ExternalApplication(
            name="App",
            description="",
            domain_id=domain.id,
            domain_role="reader",
            permissions=["glossary_read"],
            enabled=True,
        )
        db.add_all([glossary, agent, application])
        db.flush()
        # Legacy SQL represents the schema before the new publisher column, outside ORM auditing adapters.
        term_id = db.connection().scalar(
            text(
                "INSERT INTO business_term(glossary_id,name,definition,business_term_owner_id) VALUES (:glossary,'Retained','Meaning',:human) RETURNING id"
            ),
            {"glossary": glossary.id, "human": human.id},
        )
        db.connection().execute(
            text(
                "INSERT INTO business_term_revision(business_term_id,revision_number,name,definition,kind,state,created_by_id,published_by_id,creator_application_id,publisher_application_id,published_at) VALUES (:term,1,'Retained','Meaning','business_term','superseded',:human,:human,NULL,NULL,now()), (:term,2,'Retained','Meaning','business_term','published',NULL,NULL,:application,:application,now())"
            ),
            {"term": term_id, "human": human.id, "application": application.id},
        )
        human_id, agent_id, application_id = human.id, agent.id, application.id
    with engine.begin() as db:
        rows = db.execute(
            text(
                "SELECT published_by_id,publisher_application_id,publisher_agent_id FROM business_term_revision ORDER BY revision_number"
            )
        ).all()
        assert rows == [(human_id, None, None), (None, application_id, None)]
        column = next(
            row
            for row in inspect(db).get_columns("business_term_revision")
            if row["name"] == "publisher_agent_id"
        )
        assert column["nullable"]
        # Superseded agent publication remains durable history even after another publisher takes over.
        revision_id = db.scalar(
            text(
                "INSERT INTO business_term_revision(business_term_id,revision_number,name,definition,kind,state,created_by_id,publisher_agent_id,published_at) VALUES (:term,3,'Agent','Meaning','business_term','superseded',:human,:agent,now()) RETURNING id"
            ),
            {"term": term_id, "human": human_id, "agent": agent_id},
        )
        with (
            pytest.raises(DBAPIError, match="fk_term_revision_publisher_agent"),
            db.begin_nested(),
        ):
            db.execute(
                text(
                    "UPDATE business_term_revision SET publisher_agent_id=999999 WHERE id=:id"
                ),
                {"id": revision_id},
            )
    with Session(engine) as db:
        assert db.get_one(ExternalAgent, agent_id).permissions == [
            "glossary_get_context"
        ]
    with pytest.raises(RuntimeError, match="Cannot downgrade the baseline"):
        command.downgrade(config, "pg_0004_database_protections")
    with engine.connect() as db:
        assert (
            db.scalar(
                text(
                    "SELECT publisher_agent_id FROM business_term_revision WHERE id=:id"
                ),
                {"id": revision_id},
            )
            == agent_id
        )
