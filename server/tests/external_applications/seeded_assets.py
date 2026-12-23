"""Reconcile live inventory pages with retained demo Assets and relationships."""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import httpx
from sqlalchemy import select

from app.assets.model import Asset, AssetRelationship, AssetRelationshipType, AssetType
from app.data_products.model import DataProduct, DataProductAsset
from app.source_systems.model import SourceSystem
from tests.external_applications.http_contract.conftest import register
from tests.external_applications.http_contract.support import status


def check_seeded_assets(api_database, admin, url, prefix, record):
    # Derive membership independently from persisted assignment facts before asking either application.
    groups = defaultdict(dict)
    parents = defaultdict(set)
    products = defaultdict(set)
    with api_database() as db:
        systems = dict(
            db.execute(select(SourceSystem.id, SourceSystem.data_domain_id)).all()
        )
        types = dict(db.execute(select(AssetType.id, AssetType.code)).all())
        for asset in db.scalars(select(Asset).where(Asset.scan_eligible.is_(True))):
            assigned = asset.data_domain_id
            if assigned is None:
                assigned = (
                    systems.get(asset.source_system_id)
                    if asset.assignment_resolved_at is None
                    and asset.assignment_mode == "inherited"
                    else asset.effective_data_domain_id
                )
            if assigned is not None:
                groups[assigned][asset.id] = asset
        # Context counts include only visible parents and memberships within the caller's domain.
        for child, parent in db.execute(
            select(AssetRelationship.target_asset_id, AssetRelationship.source_asset_id)
            .join(
                AssetRelationshipType,
                AssetRelationshipType.id == AssetRelationship.relationship_type_id,
            )
            .where(AssetRelationshipType.code == "contains")
        ):
            parents[child].add(parent)
        for domain, asset_id, product in db.execute(
            select(
                DataProduct.domain_id, DataProductAsset.asset_id, DataProduct.id
            ).join(DataProductAsset, DataProductAsset.data_product_id == DataProduct.id)
        ):
            products[domain, asset_id].add(product)

    domains = sorted(groups, key=lambda key: (-len(groups[key]), key))[:2]
    assert len(domains) == 2
    credentials = {}

    def inspect_domain(domain):
        # Page through every eligible type, checking exact ordering and stable totals across applications.
        visible = groups[domain]
        identifiers = sorted(visible)
        headers = {"Authorization": f"Bearer {credentials[domain].token}"}
        with httpx.Client(
            base_url=url, headers=headers, trust_env=False, timeout=30
        ) as client:
            for offset in range(0, len(visible), 100):
                response = client.get(
                    prefix + "/application/assets",
                    params={"offset": offset, "limit": 100},
                )
                status(response, 200)
                page = response.json()
                assert (page["total"], page["domain_id"], page["offset"]) == (
                    len(visible),
                    domain,
                    offset,
                )
                assert [item["id"] for item in page["items"]] == identifiers[
                    offset : offset + 100
                ]
                for item in page["items"]:
                    asset = visible[item["id"]]
                    assert item["effective_domain_id"] == domain
                    assert item["qualified_name"] == asset.external_qualified_name
                    assert item["asset_type"] == types[asset.asset_type_id]
                    for field in (
                        "name",
                        "description",
                        "data_owner_id",
                        "source_system_id",
                        "status",
                        "scan_eligible",
                    ):
                        assert item[field] == getattr(asset, field), (asset.id, field)
                    for field in (
                        "first_discovered_at",
                        "last_seen_at",
                        "metadata_updated_at",
                        "data_owner_since",
                    ):
                        value = item[field]
                        assert (
                            datetime.fromisoformat(value) if value else None
                        ) == getattr(asset, field), (asset.id, field)
                    for key, expected in (
                        ("parents", parents.get(asset.id, set()).intersection(visible)),
                        ("products", products.get((domain, asset.id), set())),
                    ):
                        assert item[key + "_total"] == len(expected)
                        assert (
                            sorted(row["id"] for row in item[key])
                            == sorted(expected)[:20]
                        )
            return len(visible), sorted(
                {types[row.asset_type_id] for row in visible.values()}
            )

    try:
        # Keep administration outside the concurrent reads and retire issued identities afterwards.
        for domain in domains:
            credentials[domain] = register(admin, domain, {"asset_read"})
        with ThreadPoolExecutor(max_workers=2) as pool:
            for count, codes in pool.map(inspect_domain, domains):
                record("seeded_assets", f"{count} | {', '.join(codes)}")
    finally:
        for credential in credentials.values():
            status(
                admin.delete(
                    f"/admin/external-applications/{credential.application_id}"
                ),
                204,
            )
