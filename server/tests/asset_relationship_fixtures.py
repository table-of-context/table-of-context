"""Customize the containment metamodel inside an isolated test catalogue."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.assets.model import AssetRelationshipType, AssetRelationshipTypeConstraint


def allow_containment(db: Session, source_type: int, target_type: int) -> None:
    """Permit one extra type pair before inserting an unusual graph for a reader test."""
    contains = db.scalars(
        select(AssetRelationshipType).where(AssetRelationshipType.code == "contains")
    ).one()
    if any(
        rule.source_asset_type_id == source_type
        and rule.target_asset_type_id == target_type
        for rule in contains.constraints
    ):
        return
    contains.constraints.append(
        AssetRelationshipTypeConstraint(
            source_asset_type_id=source_type,
            target_asset_type_id=target_type,
        )
    )
    # PostgreSQL checks the endpoint types as each edge is inserted.
    db.flush()
