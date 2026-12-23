"""Worker enrichment preserves scope, REST identities and stewardship while filling missing metadata."""

from datetime import datetime
from threading import Barrier
from typing import cast
from unittest.mock import MagicMock

import pytest
from sqlalchemy import func, select

from app.assets import source_sync_service as sync
from app.assets.attribute_service import build_attributes
from app.assets.history_model import AssetHistory
from app.assets.model import Asset, AssetRelationship, AssetRelationshipType, AssetType
from app.assets.source_metadata import provider_fields
from app.connectors.models import DiscoveredAsset
from app.source_systems.model import SourceSystemConnection
from app.unity_catalog.connector.connector import UnityCatalogMetadataConnector
from app.unity_catalog.connector.mapping import qualified_name
from app.unity_catalog.connector.volumes import volume_asset
from app.unity_catalog.lineage.sql import DatabricksSqlLineageAdapter
from app.unity_catalog.sql_warehouse.client import (
    DatabricksSqlClient,
    DatabricksSqlError,
    TruncatedSqlPage,
)
from app.unity_catalog.sql_warehouse.connector import DatabricksSqlWarehouseConnector
from app.unity_catalog.sql_warehouse.model import (
    SqlExtractionCheckpoint,
    SqlExtractionPhase,
)
from app.unity_catalog.sql_warehouse.normalization import column_values
from tests.source_systems.test_scan_policy_mysql import world as world
from tests.unity_catalog.test_runtime_worker import runtime as runtime
from tests.unity_catalog.test_sql_warehouse_worker import run_sql, setup_sql


def test_no_existing_catalogs_never_certifies_historical_coverage(
    world, runtime, monkeypatch
):
    # An approved mapping without imported roots is not a successful empty system-table query.
    db, _, _, source, _ = world
    stored = db.scalar(
        select(SourceSystemConnection).where(
            SourceSystemConnection.source_system_id == source.id
        )
    )
    assert stored is not None
    stored.connection_options_json = {
        **stored.connection_options_json,
        "import_runtime_lineage": False,
        "sql_enrichment_enabled": True,
    }
    db.commit()
    calls = []

    def execute(client, statement, *args, **kwargs):
        # Connectivity may be tested, but no inventory query may certify this unimported scope.
        calls.append(statement)
        assert "current_user()" in statement
        return [
            {
                "current_user": "synthetic",
                "current_catalog": "main",
                "current_schema": "sales",
            }
        ]

    monkeypatch.setattr(DatabricksSqlClient, "execute", execute)
    run = run_sql(world)
    assert run.status == "succeeded", run.error_message
    assert run.sql_warehouse_result is not None
    phases = {phase.phase: phase for phase in run.sql_warehouse_result.phases}
    assert phases["context"].status == "succeeded"
    assert "table_lineage" not in phases and "column_lineage" not in phases
    assert all(
        p.status == "disabled" for name, p in phases.items() if name != "context"
    )
    assert len(calls) == 1 and "current_user()" in calls[0]
    assert (
        db.scalar(
            select(func.count())
            .select_from(SqlExtractionCheckpoint)
            .where(SqlExtractionCheckpoint.source_system_id == source.id)
        )
        == 0
    )
    assert set(
        db.scalars(
            select(SqlExtractionPhase.phase).where(SqlExtractionPhase.run_id == run.id)
        )
    ) == {"context"}


def test_sql_missing_attributes_and_comment_precedence(world, runtime, monkeypatch):
    # SQL fills unavailable typed facts and provider comments while preserving stewardship and explicit REST values.
    db, source, _ = setup_sql(world, monkeypatch)
    table = db.scalar(
        select(Asset).where(
            Asset.source_system_id == source.id,
            Asset.external_qualified_name
            == qualified_name(source.code, "main", "sales", "first"),
        )
    )
    view = db.scalar(
        select(Asset).where(
            Asset.source_system_id == source.id,
            Asset.external_qualified_name
            == qualified_name(source.code, "main", "sales", "report"),
        )
    )
    column = db.scalar(
        select(Asset).where(
            Asset.source_system_id == source.id,
            Asset.external_qualified_name
            == qualified_name(source.code, "main", "sales", "first", "id"),
        )
    )
    assert table is not None and view is not None and column is not None
    table.description = "Steward description"
    db.commit()
    assert table.metadata_json is not None
    assert (
        table.metadata_json["_source_sync"]["field_ownership"]["description"]
        == "steward"
    )
    before = {
        item.attribute_type.code: item.value
        for item in build_attributes(column, db).items
    }
    assert before.get("precision") is None and before.get("scale") is None
    original = DatabricksSqlClient.execute
    reported_type = "INT"

    def execute(client, statement, *args, **kwargs):
        # These typed information-schema values exercise the real shared attribute and comment writers.
        if "system.information_schema.columns " in statement:
            return [
                {
                    "table_catalog": "main",
                    "table_schema": "sales",
                    "table_name": "first",
                    "column_name": "id",
                    "data_type": reported_type,
                    "full_data_type": reported_type.lower(),
                    "numeric_precision": "64",
                    "numeric_scale": "0",
                    "is_nullable": "YES",
                }
            ]
        if "system.information_schema.tables " in statement:
            return [
                {
                    "table_catalog": "main",
                    "table_schema": "sales",
                    "table_name": "first",
                    "comment": "SQL cannot replace stewardship",
                },
                {
                    "table_catalog": "main",
                    "table_schema": "sales",
                    "table_name": "report",
                    "comment": "SQL fallback description",
                },
            ]
        return original(client, statement, *args, **kwargs)

    monkeypatch.setattr(DatabricksSqlClient, "execute", execute)
    run = run_sql(world)
    assert run.status == "succeeded", run.error_message
    db.refresh(column)
    db.refresh(table)
    db.refresh(view)
    after = {
        item.attribute_type.code: item.value
        for item in build_attributes(column, db).items
    }
    assert after["precision"] == 64 and after["scale"] == 0
    assert after["data_type"] == before["data_type"]
    assert table.description == "Steward description"
    assert view.description == "SQL fallback description"
    # The SQL observations have their own history even when REST or stewardship owns the effective field.
    history = {
        row.asset_id: row.changed_fields_json
        for row in db.scalars(
            select(AssetHistory).where(AssetHistory.scan_run_id == run.id)
        )
    }
    assert history[table.id]["/asset/metadata_json/_databricks_sql/tables/comment"][
        "new"
    ] == ("SQL cannot replace stewardship")
    assert "/asset/description" not in history[table.id]
    assert (
        history[column.id]["/asset/metadata_json/_databricks_sql/columns/data_type"][
            "new"
        ]
        == "INT"
    )
    # A new SQL type report advances its own revision while the effective REST type remains authoritative.
    reported_type = "BIGINT"
    refreshed = run_sql(world)
    assert refreshed.status == "succeeded", refreshed.error_message
    revision = db.scalar(
        select(AssetHistory).where(
            AssetHistory.asset_id == column.id, AssetHistory.scan_run_id == refreshed.id
        )
    )
    assert revision is not None
    type_change = revision.changed_fields_json[
        "/asset/metadata_json/_databricks_sql/columns/data_type"
    ]
    assert type_change == {
        "old_present": True,
        "new_present": True,
        "old": "INT",
        "new": "BIGINT",
    }
    assert "/attributes/data_type" not in revision.changed_fields_json
    assert view.metadata_json is not None
    owner = view.metadata_json["_source_sync"]
    assert owner["field_ownership"]["description"] == "sql"
    # A later valid REST comment regains primary authority; SQL must not claim a steward-owned field.
    incoming = DiscoveredAsset(
        asset_type_code="view",
        name=view.name,
        external_qualified_name=view.external_qualified_name,
        description="Authoritative REST description",
    )
    restored = provider_fields(owner, incoming, new=False)
    restored_fields = restored["field_ownership"]
    assert isinstance(restored_fields, dict)
    assert restored_fields["description"] == "source"
    assert restored["source_description"] == "Authoritative REST description"
    preserved = provider_fields(
        table.metadata_json["_source_sync"], incoming, new=False
    )
    preserved_fields = preserved["field_ownership"]
    assert isinstance(preserved_fields, dict)
    assert preserved_fields["description"] == "steward"


def test_files_import_beneath_existing_volume_without_refreshing_it(
    world, runtime, monkeypatch
):
    # File observations reuse the stable Volume and schema identities from prior REST discovery.
    db, source, _ = setup_sql(world, monkeypatch)
    schema = db.scalar(
        select(Asset).where(
            Asset.source_system_id == source.id,
            Asset.external_qualified_name
            == qualified_name(source.code, "main", "sales"),
        )
    )
    assert schema is not None
    item = volume_asset(
        source.code,
        "main",
        "sales",
        {"name": "fixture_files", "volume_id": "fixture-volume"},
        relationships=True,
    )
    volume = sync.upsert_asset_from_source(
        db,
        source_system=source,
        asset_type=sync.resolve_asset_type(db, "volume"),
        name=item.name,
        external_id=item.external_id,
        external_qualified_name=item.external_qualified_name,
        metadata_json={
            "_source_sync": {
                **provider_fields({}, item, new=True),
                "connector_type": "unity_catalog",
                "scope_root": "main",
                "identity_base": item.external_id,
            }
        },
        seen_at=datetime(2026, 11, 28),
    ).asset
    kind = db.scalar(
        select(AssetRelationshipType).where(AssetRelationshipType.code == "contains")
    )
    assert kind is not None
    sync.upsert_asset_relationship(
        db,
        relationship_type=kind,
        source=schema,
        target=volume,
        metadata_json={"origin": "source_sync", "source_system_id": source.id},
    )
    stored = db.scalar(
        select(SourceSystemConnection).where(
            SourceSystemConnection.source_system_id == source.id
        )
    )
    assert stored is not None
    stored.connection_options_json = {
        **stored.connection_options_json,
        "sql_volume_files": True,
    }
    db.commit()
    volume_id, volume_seen = volume.id, volume.last_seen_at

    def pages(connector, locator, token):
        # Directory listings expose only metadata; no file body or independent volume discovery is needed.
        assert token is None
        if locator == item.external_qualified_name:
            return [{"name": "nested", "is_directory": True}], None
        assert locator.endswith("/nested")
        return [
            {
                "name": "synthetic.txt",
                "is_directory": False,
                "file_size": 42,
                "last_modified": 123,
            }
        ], None

    monkeypatch.setattr(UnityCatalogMetadataConnector, "volume_directory_page", pages)
    run = run_sql(world)
    assert run.status == "succeeded", run.error_message
    files = list(
        db.scalars(
            select(Asset)
            .join(AssetType)
            .where(
                Asset.source_system_id == source.id,
                AssetType.code.in_(("directory", "file")),
            )
        )
    )
    assert {asset.name for asset in files} == {"nested", "synthetic.txt"}
    assert (
        db.scalar(
            select(func.count())
            .select_from(Asset)
            .join(AssetType)
            .where(Asset.source_system_id == source.id, AssetType.code == "volume")
        )
        == 1
    )
    db.refresh(volume)
    assert volume.id == volume_id and volume.last_seen_at == volume_seen
    file_ids = {asset.id for asset in files}
    nested = next(asset for asset in files if asset.name == "nested")
    child = next(asset for asset in files if asset.name == "synthetic.txt")
    assert (
        db.scalar(
            select(AssetRelationship.id).where(
                AssetRelationship.source_asset_id == volume.id,
                AssetRelationship.target_asset_id == nested.id,
                AssetRelationship.relationship_type_id == kind.id,
            )
        )
        is not None
    )
    assert (
        db.scalar(
            select(AssetRelationship.id).where(
                AssetRelationship.source_asset_id == nested.id,
                AssetRelationship.target_asset_id == child.id,
                AssetRelationship.relationship_type_id == kind.id,
            )
        )
        is not None
    )
    db.rollback()
    repeat = run_sql(world)
    assert repeat.status == "succeeded", repeat.error_message
    assert (
        set(
            db.scalars(
                select(Asset.id)
                .join(AssetType)
                .where(
                    Asset.source_system_id == source.id,
                    AssetType.code.in_(("directory", "file")),
                )
            )
        )
        == file_ids
    )


def test_referential_query_resolves_owner_and_reference_columns():
    # SQL joins connect FK declarations to the owning table and ordinal-matched referenced columns.
    client = MagicMock(spec=DatabricksSqlClient)
    client.execute.return_value = []
    connector = DatabricksSqlWarehouseConnector(
        client=cast(DatabricksSqlClient, client)
    )
    assert list(
        connector.information_pages("referential_constraints", "fixture_catalog")
    ) == [[]]
    statement, parameters = client.execute.call_args.args
    assert "JOIN system.information_schema.table_constraints t" in statement
    assert "LEFT JOIN system.information_schema.key_column_usage k" in statement
    assert "k.position_in_unique_constraint=u.ordinal_position" in statement
    assert "u.column_name AS referenced_column_name" in statement
    assert "t.table_catalog=:catalog" in statement
    assert parameters == [
        {"name": "catalog", "value": "fixture_catalog", "type": "STRING"}
    ]


def test_precise_numeric_values_normalize_without_turning_null_into_zero():
    # SQL DECIMAL facts preserve precision/scale and distinguish unavailable values from explicit zero/false.
    assert column_values(
        {
            "data_type": "DECIMAL",
            "full_data_type": "decimal(12,2)",
            "numeric_precision": "12",
            "numeric_scale": "2",
            "is_nullable": "NO",
        }
    ) == {
        "data_type": "DECIMAL",
        "native_type": "decimal(12,2)",
        "precision": 12,
        "scale": 2,
        "nullable": False,
    }
    assert (
        column_values(
            {"numeric_precision": None, "numeric_scale": "invalid", "is_nullable": None}
        )
        == {}
    )


@pytest.mark.parametrize("phase", ["table_lineage", "column_lineage", "audit"])
def test_system_queries_use_allowlisted_order_keys_and_bound_catalogs(phase):
    # Stable explicit keys work in Databricks ORDER BY without unsupported star expansion or interpolated names.
    client = MagicMock(spec=DatabricksSqlClient)
    client.execute.return_value = []
    connector = DatabricksSqlWarehouseConnector(
        client=cast(DatabricksSqlClient, client)
    )
    if phase != "audit":
        connector = DatabricksSqlLineageAdapter(cast(DatabricksSqlClient, client))
    catalog = "fixture'; DROP TABLE business_data"
    assert list(
        connector.system_pages(
            phase, "2026-11-28T00:00:00", "2026-11-29T00:00:00", [catalog]
        )
    ) == [[]]
    statement, parameters = client.execute.call_args.args
    assert "to_json(struct(*))" not in statement
    assert "ORDER BY event_time" in statement
    assert "request_id" in statement if phase == "audit" else "event_id" in statement
    assert catalog not in statement
    assert any(parameter["value"] == catalog for parameter in parameters)


@pytest.mark.parametrize("phase", ["table_lineage", "column_lineage"])
def test_lineage_projection_and_wide_page_recovery(phase):
    # A truncated second page must retry from the last complete offset with the same scope.

    client = MagicMock(spec=DatabricksSqlClient)
    page = [{"event_id": str(i)} for i in range(53_000)]
    client.execute.side_effect = [
        page,
        TruncatedSqlPage("incomplete_results"),
        [{"event_id": "53000"}],
    ]
    reader = DatabricksSqlLineageAdapter(client, maximum_rows=150_000)
    pages = list(reader.system_pages(phase, "2026-01-01", "2026-01-02", ["main"]))
    assert [row["event_id"] for batch in pages for row in batch] == [
        str(i) for i in range(53_001)
    ]
    calls = client.execute.call_args_list
    assert [call.args[0].split(" LIMIT ")[1] for call in calls] == [
        "53000 OFFSET 0",
        "53000 OFFSET 53000",
        "26500 OFFSET 53000",
    ]
    assert calls[0].args[1] == calls[1].args[1] == calls[2].args[1]
    fields = calls[0].args[0].split(" FROM ")[0].removeprefix("SELECT ").split(", ")
    required = {"event_id", "workspace_id", "entity_type", "entity_id", "event_time"}
    for side in ("source", "target"):
        required.update(
            f"{side}_table_{suffix}" for suffix in ("catalog", "schema", "name")
        )
        if phase == "column_lineage":
            required.add(f"{side}_column_name")
    assert set(fields) == required


@pytest.mark.parametrize("overflow", [False, True])
def test_lineage_does_not_checkpoint_overflow(overflow):
    # A last-page sentinel distinguishes a full accepted window from a row beyond the operator cap.

    client = MagicMock(spec=DatabricksSqlClient)
    client.execute.side_effect = [[{}] * 500, [{}] if overflow else []]
    reader = DatabricksSqlLineageAdapter(client, maximum_rows=500)
    pages = reader.system_pages("table_lineage", "2026-01-01", "2026-01-02", ["main"])
    assert len(next(pages)) == 500
    if overflow:
        with pytest.raises(DatabricksSqlError, match="incomplete_results"):
            next(pages)
    else:
        assert not any(pages)
    assert client.execute.call_args.args[0].endswith("LIMIT 1 OFFSET 500")


def test_lineage_rejects_repeated_truncation_and_malformed_results():
    # A provider failure cannot become a successful empty scan through a fallback.

    client = MagicMock(spec=DatabricksSqlClient)
    reader = DatabricksSqlLineageAdapter(client, maximum_rows=1000)
    for error, count in [
        (TruncatedSqlPage("incomplete_results"), 2),
        (DatabricksSqlError("incomplete_results"), 1),
    ]:
        client.reset_mock()
        client.execute.side_effect = error
        with pytest.raises(DatabricksSqlError, match="incomplete_results"):
            list(
                reader.system_pages(
                    "column_lineage", "2026-01-01", "2026-01-02", ["main"]
                )
            )
        assert client.execute.call_count == count


@pytest.mark.parametrize("overflow", [False, True])
def test_column_partitions_share_a_single_limit(monkeypatch, overflow):
    # Four simultaneous reads must include every bucket, with one cap across all pages.
    monkeypatch.setattr("app.unity_catalog.lineage.sql._PAGE_SIZE", 4)
    start = Barrier(4, timeout=5)
    clients = []
    calls = []

    def new_client(stop):
        # Each partition has independent transport state and all use the same credentials and scope.
        client = MagicMock(spec=DatabricksSqlClient)
        clients.append(client)

        def execute(statement, parameters, **limits):
            part = int(statement.split(" = ")[-1].split(" ORDER BY")[0])
            assert "pmod(hash(" in statement
            assert limits["maximum_rows"] == 4
            calls.append((part, parameters))
            if "OFFSET 0" in statement:
                start.wait()
                return [{"event_id": str(part * 4 + j)} for j in range(4)]
            assert "OFFSET 4" in statement
            return [{"event_id": "extra"}] if overflow and part == 0 else []

        client.execute.side_effect = execute
        return client

    base = MagicMock(spec=DatabricksSqlClient)
    adapter = DatabricksSqlLineageAdapter(base, maximum_rows=16, new_client=new_client)
    pages = adapter.system_pages(
        "column_lineage", "2026-01-01", "2026-01-02", ["main"], table_records=4
    )
    if overflow:
        with pytest.raises(DatabricksSqlError, match="incomplete_results"):
            next(pages)
    else:
        assert [row["event_id"] for batch in pages for row in batch] == [
            str(j) for j in range(16)
        ]
        assert sorted(part for part, _ in calls) == [0, 0, 1, 1, 2, 2, 3, 3]
    assert len(clients) == 4
    assert all(params == calls[0][1] for _, params in calls)
    for client in clients:
        client.close.assert_called_once_with()
    base.execute.assert_not_called()


def test_failed_column_partition_stops_siblings_before_yielding():
    # A permission failure stops outstanding work without publishing a successful partial result.
    start = Barrier(4, timeout=5)
    closed = []

    def new_client(stop):
        client = MagicMock(spec=DatabricksSqlClient)

        def execute(statement, parameters, **limits):
            start.wait()
            if " = 2 ORDER BY" in statement:
                raise DatabricksSqlError("permission_denied")
            assert stop.wait(5)
            return [{"event_id": "partial"}]

        client.execute.side_effect = execute
        client.close.side_effect = lambda: closed.append(True)
        return client

    adapter = DatabricksSqlLineageAdapter(
        MagicMock(spec=DatabricksSqlClient), maximum_rows=500000, new_client=new_client
    )
    with pytest.raises(DatabricksSqlError, match="permission_denied"):
        next(
            adapter.system_pages(
                "column_lineage",
                "2026-01-01",
                "2026-01-02",
                ["main"],
                table_records=30000,
            )
        )
    assert len(closed) == 4


@pytest.mark.parametrize(
    ("phase", "maximum", "observed"),
    [
        ("table_lineage", 500000, 30000),
        ("column_lineage", 500000, 0),
        ("column_lineage", 50000, 30000),
    ],
)
def test_small_or_table_windows_keep_a_single_reader(phase, maximum, observed):
    # A generous row limit alone is insufficient reason to issue concurrent queries.
    base = MagicMock(spec=DatabricksSqlClient)
    base.execute.return_value = []
    new_client = MagicMock()
    adapter = DatabricksSqlLineageAdapter(
        base, maximum_rows=maximum, new_client=new_client
    )
    assert list(
        adapter.system_pages(
            phase, "2026-01-01", "2026-01-02", ["main"], table_records=observed
        )
    ) == [[]]
    base.execute.assert_called_once()
    new_client.assert_not_called()
