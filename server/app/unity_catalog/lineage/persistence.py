"""Normalize observed SQL lineage into the common Data Flow relationship model."""

import json
from collections.abc import Iterator
from datetime import UTC, datetime
from functools import lru_cache
from itertools import batched, product
from typing import TYPE_CHECKING

from sqlalchemy import ARRAY, Integer, String, any_, cast, func, insert, select
from sqlalchemy.orm import Session

from app.assets.model import Asset, AssetRelationship, AssetRelationshipType
from app.assets.relationship_service import validate_relationship
from app.authorization.contribution_catalogue import ContributionAction as CA
from app.authorization.contribution_catalogue import ContributionSubject as CS
from app.authorization.contributions import (
    ContributionScope,
    require_background_contribution,
)
from app.source_systems.lineage_model import SourceLineageObservation
from app.source_systems.model import SourceSystemSyncRun
from app.unity_catalog.connector.mapping import qualified_name
from app.unity_catalog.sql_warehouse.persistence import (
    Row,
    asset_index,
    event_times,
    fingerprint,
)
from app.unity_catalog.sql_warehouse.schemas import SqlPhaseOutcome

if TYPE_CHECKING:
    from app.source_systems.sync_service import RunContext


def lineage(
    db: Session,
    context: "RunContext",
    phase: str,
    rows: list[Row],
    outcome: SqlPhaseOutcome,
    *,
    window_start: datetime,
    window_end: datetime,
) -> None:
    # Validate the complete historical batch before any evidence or checkpoint can commit.
    times = event_times(rows, window_start, window_end)
    if not rows:
        return
    # Reuse encoded endpoints within this phase only. Eligibility is still evaluated afresh.
    encode = lru_cache(maxsize=32_768)(qualified_name)

    def locator(row: Row, side: str) -> str | None:
        # Missing provider segments cannot identify a unique Table of Context endpoint.
        names = [
            row.get(side + suffix)
            for suffix in ("_table_catalog", "_table_schema", "_table_name")
        ]
        if phase == "column_lineage":
            names.append(row.get(side + "_column_name"))
        if not all(names):
            return None
        return encode(context.source_code, *[str(name) for name in names])

    # Only actual observed endpoints become Data Flow edges; SQL definitions and names imply no relationships.
    locators = {
        name
        for row in rows
        for side in ("source", "target")
        if (name := locator(row, side))
    }
    index = asset_index(db, context, locators=locators)
    # Older observations were keyed by Table of Context IDs. Include retired generations
    # at these exact paths when checking those keys, without making them eligible.
    generations: dict[str, list[int]] = {}
    for path, asset_id in db.execute(
        select(Asset.external_qualified_name, Asset.id).where(
            Asset.source_system_id == context.source_id,
            Asset.external_qualified_name.in_(index.keys()),
        )
    ):
        if path is not None:
            generations.setdefault(path, []).append(asset_id)

    # Check both key formats without letting many retired generations
    # exceed PostgreSQL's bind limit or discard legitimate new events.
    def candidate_keys(
        events: dict[str, tuple[Asset, Asset, Row]],
    ) -> Iterator[tuple[str, str]]:
        for current, (left, right, evidence) in events.items():
            yield current, current
            for pair in product(
                generations[left.external_qualified_name or ""],
                generations[right.external_qualified_name or ""],
            ):
                yield fingerprint([*pair, evidence]), current

    kind = db.scalar(
        select(AssetRelationshipType).where(AssetRelationshipType.code == "data_flow")
    )
    if kind is None:
        raise ValueError("Data Flow relationship type unavailable")
    now = datetime.now(UTC).replace(tzinfo=None)
    # Keep one atomic checkpoint, but resolve repeated events and shared edges in bounded groups.
    provider = "databricks_sql_" + phase
    allowed = {"column"} if phase == "column_lineage" else {"table", "view"}
    created = 0
    for batch in batched(zip(rows, times, strict=True), 500):
        events: dict[str, tuple[Asset, Asset, Row]] = {}
        scopes: set[ContributionScope] = set()
        for row, timestamp in batch:
            up = index.get(locator(row, "source") or "")
            down = index.get(locator(row, "target") or "")
            if (
                up is None
                or down is None
                or up.id == down.id
                or up.asset_type.code not in allowed
                or down.asset_type.code not in allowed
            ):
                outcome.unresolved += 1
                continue
            scopes.update(
                ContributionScope(CS.DATA_ASSET, asset.resolve_domain_id())
                for asset in (up, down)
            )
            # Multiple executions can support one visible edge. Normalize equivalent event instants.
            event: Row = {
                key: row.get(key)
                for key in (
                    "event_id",
                    "event_time",
                    "workspace_id",
                    "entity_type",
                    "entity_id",
                )
            }
            event["event_time"] = timestamp.isoformat()
            # Provider events describe directed paths. Replaying a historical row
            # after name reuse must not bind it to a new generation of either endpoint.
            source = up.external_qualified_name
            target = down.external_qualified_name
            assert source and target
            key = fingerprint([source, target, event])
            events[key] = (up, down, event)
        if not events:
            continue
        # The contribution locks cover both endpoints and remain held until the phase commits.
        require_background_contribution(db, CA.RELATIONSHIPS, list(scopes))
        seen: set[str] = set()
        for candidates in batched(candidate_keys(events), 2000):
            keys = dict(candidates)
            # Bind a single array so prepared plans can use the unique index even
            # when a fresh import has no planner statistics for its observations.
            known = db.scalars(
                select(SourceLineageObservation.observation_key).where(
                    SourceLineageObservation.source_system_id == context.source_id,
                    SourceLineageObservation.provider == provider,
                    SourceLineageObservation.observation_key
                    == any_(cast(list(keys), ARRAY(String))),
                )
            )
            seen.update(keys[key] for key in known)
        for key in seen:
            del events[key]
        if not events:
            continue

        # Resolve only the requested pairs. Manual and previously observed edges keep their IDs.
        # Unzip in one pass so PostgreSQL matches aligned endpoints, never their cross product.
        pairs = {(up.id, down.id) for up, down, _ in events.values()}
        sources, targets = zip(*pairs, strict=True)
        requested = (
            func.unnest(
                cast(list(sources), ARRAY(Integer)),
                cast(list(targets), ARRAY(Integer)),
            )
            .table_valued("upstream", "downstream")
            .render_derived()
        )
        edge = AssetRelationship.__table__
        edge_ids = {
            (source_id, target_id): edge_id
            for source_id, target_id, edge_id in db.execute(
                select(edge.c.source_asset_id, edge.c.target_asset_id, edge.c.id)
                .join(
                    requested,
                    (edge.c.source_asset_id == requested.c.upstream)
                    & (edge.c.target_asset_id == requested.c.downstream),
                )
                .where(edge.c.relationship_type_id == kind.id)
            )
        }
        # Validate each missing pair once, even when multiple events support it.
        pending: dict[tuple[int, int], dict[str, object]] = {}
        for up, down, _ in events.values():
            pair = (up.id, down.id)
            if pair in edge_ids or pair in pending:
                continue
            validate_relationship(kind, up, down)
            pending[pair] = {
                "relationship_type_id": kind.id,
                "source_asset_id": up.id,
                "target_asset_id": down.id,
                "metadata_json": {
                    "origin": "source_lineage",
                    "source_system_id": context.source_id,
                },
            }

        if pending:
            # PostgreSQL may return inserts in any order. Link evidence by directed pair.
            inserted = db.execute(
                insert(AssetRelationship.__table__).returning(
                    AssetRelationship.source_asset_id,
                    AssetRelationship.target_asset_id,
                    AssetRelationship.id,
                ),
                list(pending.values()),
            )
            for source_id, target_id, edge_id in inserted:
                edge_ids[source_id, target_id] = edge_id
            created += len(pending)

        # Serialize only new evidence. Overlapping windows often contain only known events.
        db.execute(
            insert(SourceLineageObservation.__table__),
            [
                {
                    "source_system_id": context.source_id,
                    "provider": provider,
                    "observation_key": key,
                    "relationship_id": edge_ids[up.id, down.id],
                    "upstream_asset_id": up.id,
                    "downstream_asset_id": down.id,
                    "first_seen_at": now,
                    "last_seen_at": now,
                    "first_run_id": context.run_id,
                    "last_run_id": context.run_id,
                    "scan_policy_id": context.scan_policy_id,
                    "coverage": "partial",
                    "evidence": json.dumps(evidence, separators=(",", ":"))[:500],
                }
                for key, (up, down, evidence) in events.items()
            ],
        )
        outcome.matched += len(events)
    # Update the run once so its row is not rewritten for every new relationship.
    if created:
        db.get_one(SourceSystemSyncRun, context.run_id).relationships_created += created
