"""Exercise the installation guards directly, independently of API validation."""

import pytest
from alembic import command
from sqlalchemy import Connection
from sqlalchemy.exc import IntegrityError


def rejected(db: Connection, sql: str, reason: str) -> None:
    # Each failed write should roll back only its savepoint.
    with pytest.raises(IntegrityError, match=reason) as failure, db.begin_nested():
        db.exec_driver_sql(sql)
    assert getattr(failure.value.orig, "sqlstate", None) == "23514"


def test_optional_asset_keys_require_their_parents(migration_catalogue) -> None:
    # Manual assets may omit the entire chain, but cannot supply a dangling child.
    engine, _ = migration_catalogue
    with engine.begin() as db:
        db.exec_driver_sql("INSERT INTO asset(asset_type_id,name) VALUES (1,'manual')")
        for column, check in (
            ("assignment_rule_id", "assignment_rule_policy"),
            ("assignment_policy_id", "assignment_policy_source"),
            ("filter_group_policy_id", "filter_policy_group"),
            ("filter_group_id", "filter_group_source"),
            ("discovery_container_id", "container_source"),
        ):
            rejected(db, f"UPDATE asset SET {column}=999", "ck_asset_" + check)


def test_relationship_rules_apply_to_edges_and_definition_edits(
    migration_catalogue,
) -> None:
    # The seeded types distinguish containment from self-referencing foreign keys.
    engine, _ = migration_catalogue
    with engine.begin() as db:
        db.exec_driver_sql(
            "INSERT INTO asset(asset_type_id,name) VALUES (5,'table'),(7,'column')"
        )
        db.exec_driver_sql("SET CONSTRAINTS recheck_endpoint_pairs IMMEDIATE")
        insert = "INSERT INTO asset_relationship(relationship_type_id,source_asset_id,target_asset_id) VALUES "
        rejected(db, insert + "(1,1,1)", "forbids self-links")
        rejected(db, insert + "(1,2,1)", "endpoint types")
        db.exec_driver_sql(insert + "(1,1,2),(4,1,1)")
        rejected(
            db,
            "UPDATE asset_relationship SET target_asset_id=1 WHERE relationship_type_id=1",
            "forbids self-links",
        )
        for sql in (
            "UPDATE asset SET asset_type_id=1 WHERE id=2",
            "UPDATE asset_relationship_type SET allow_self=false WHERE id=4",
            "DELETE FROM asset_relationship_type_constraint WHERE relationship_type_id=1 AND source_asset_type_id=5 AND target_asset_type_id=7",
        ):
            rejected(db, sql, "invalidates existing")
        # A custom type starts unrestricted. Its first allowed pair must cover existing links.
        db.exec_driver_sql(
            "INSERT INTO asset_relationship_type(code,name) VALUES ('custom','Custom')"
        )
        db.exec_driver_sql(insert + "(5,2,1)")
        pair = "INSERT INTO asset_relationship_type_constraint(relationship_type_id,source_asset_type_id,target_asset_type_id) VALUES "
        rejected(db, pair + "(5,5,7)", "invalidates existing")
        db.exec_driver_sql(pair + "(5,7,5)")
        assert (
            db.exec_driver_sql("SELECT count(*) FROM asset_relationship").scalar_one()
            == 3
        )


def test_family_format_across_majors_and_environments(migration_catalogue) -> None:
    # A sole draft can switch format before the family acquires other products.
    engine, _ = migration_catalogue
    with engine.begin() as db:
        db.exec_driver_sql(
            "INSERT INTO users(username,password,email) VALUES ('owner','unused','owner@example.org')"
        )
        db.exec_driver_sql(
            "INSERT INTO domain(name,description,functional_owner_id) VALUES ('test','test',1)"
        )
        db.exec_driver_sql("INSERT INTO data_product_family(public_id) VALUES ('test')")
        insert = """INSERT INTO data_product(family_id,publication_method,name,definition,type,
            update_frequency,data_product_owner_id,domain_id,certification_status,
            major_version,predecessor_id,environment,data_format)
            VALUES (1,'steward_ui','test','test','subject-oriented','daily',1,1,false,"""
        db.exec_driver_sql(insert + "1,NULL,'catalog','structured')")
        db.exec_driver_sql("UPDATE data_product SET data_format='unstructured'")
        rejected(db, insert + "2,1,'catalog','structured')", "Data format is fixed")
        rejected(db, insert + "1,NULL,'dev','structured')", "Data format is fixed")
        db.exec_driver_sql(insert + "2,1,'catalog','unstructured')")
        rejected(
            db,
            "UPDATE data_product SET data_format='structured' WHERE id=1",
            "Data format is fixed",
        )


@pytest.mark.parametrize(
    "change",
    [
        "INSERT INTO asset_type(code,name) VALUES ('custom','Custom')",
        "UPDATE asset_type SET name='SYSTEM' WHERE id=1",
        "DELETE FROM strategic_driver WHERE id=1",
        "UPDATE branding_profile SET revision=1",
    ],
)
def test_custom_reference_data_blocks_downgrade(
    migration_catalogue, change: str
) -> None:
    # No seed rows or revision metadata may be removed by a refused reversal.
    engine, config = migration_catalogue
    with engine.begin() as db:
        db.exec_driver_sql(change)
        before = db.exec_driver_sql("SELECT * FROM asset_type ORDER BY id").all()
    with pytest.raises(RuntimeError, match="differs from installation defaults"):
        command.downgrade(config, "base")
    with engine.connect() as db:
        assert (
            db.exec_driver_sql("SELECT * FROM asset_type ORDER BY id").all() == before
        )
        assert (
            db.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one()
            == "pg_0005_reference_data"
        )
