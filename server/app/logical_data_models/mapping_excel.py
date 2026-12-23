"""Review and apply explicit physical implementations without touching Business links."""

import hashlib
import hmac
import json
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from fastapi import HTTPException
from sqlalchemy import Select, or_, select, tuple_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.orm.exc import StaleDataError

from app.assets.definition_service import MAX_ROWS, global_asset_name
from app.assets.model import Asset
from app.audit.events import AuditEvent, AuditSubject
from app.audit.service import set_audit_actor
from app.audit.writer import write_audit_event
from app.core.config import encryption_key
from app.source_systems.model import SourceSystem
from app.users.model import User

from .link_service import PhysicalMapping, editable_model
from .mapping_workbook import (
    Entry,
    Key,
    MappingExcelPreview,
    MappingExcelRow,
    parse,
    workbook,
)
from .model import (
    LogicalAttribute,
    LogicalAttributeAssetMapping,
    LogicalDataModel,
    LogicalEntity,
    LogicalEntityAssetMapping,
)


@dataclass
class Item:
    # Preserve retired pairs so a later SET can reactivate their original mapping type.
    record: LogicalEntity | LogicalAttribute
    links: list[PhysicalMapping] = field(default_factory=list)

    @property
    def active(self) -> list[int]:
        # A legacy item may have more than one implementation.
        return [link.asset_id for link in self.links if link.status == "active"]


def _read[T](db: Session, query: Select[T], lock: bool) -> list[T]:
    # Confirmation holds the reviewed records until the entire batch has been saved.
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return list(db.scalars(query))


def _items(db: Session, model_id: int, lock: bool) -> dict[Key, Item]:
    # Read each level in bulk and exclude unpublished ancestry.
    entities = {
        e.id: e
        for e in _read(
            db,
            select(LogicalEntity)
            .where(
                LogicalEntity.logical_data_model_id == model_id,
                LogicalEntity.status == "published",
            )
            .order_by(LogicalEntity.code)
            .limit(MAX_ROWS + 1),
            lock,
        )
    }
    if len(entities) > MAX_ROWS:
        raise HTTPException(413, "The model exceeds 5,000 mapping rows.")
    attributes = _read(
        db,
        select(LogicalAttribute)
        .where(
            LogicalAttribute.logical_entity_id.in_(entities.keys()),
            LogicalAttribute.status == "published",
        )
        .order_by(LogicalAttribute.logical_entity_id, LogicalAttribute.code)
        .limit(MAX_ROWS - len(entities) + 1),
        lock,
    )
    if len(entities) + len(attributes) > MAX_ROWS:
        raise HTTPException(413, "The model exceeds 5,000 mapping rows.")
    items: dict[Key, Item] = {(e.code, None): Item(e) for e in entities.values()}
    by_attribute = {a.id: Item(a) for a in attributes}
    for a in attributes:
        items[entities[a.logical_entity_id].code, a.code] = by_attribute[a.id]
    # Business mappings are deliberately outside the workbook transaction.
    for el in _read(
        db,
        select(LogicalEntityAssetMapping).where(
            LogicalEntityAssetMapping.logical_entity_id.in_(entities.keys())
        ),
        lock,
    ):
        items[entities[el.logical_entity_id].code, None].links.append(el)
    for al in _read(
        db,
        select(LogicalAttributeAssetMapping).where(
            LogicalAttributeAssetMapping.logical_attribute_id.in_(by_attribute.keys())
        ),
        lock,
    ):
        by_attribute[al.logical_attribute_id].links.append(al)
    return items


def _assets(
    db: Session, items: dict[Key, Item], entries: list[Entry], lock: bool
) -> dict[int, Asset]:
    # Match the entire source-qualified name, including the Table of Context fallback for local Assets.
    names = {entry.target for entry in entries if entry.target}
    ids = {identity for item in items.values() for identity in item.active}
    # Resolve source codes once, then use the catalogue's indexed source/locator pairs.
    # The canonical name comparison in review remains authoritative for local fallback names.
    locators = [name.split("::", 1) for name in names if "::" in name]
    sources = (
        {
            code: source_id
            for code, source_id in db.execute(
                select(SourceSystem.code, SourceSystem.id).where(
                    SourceSystem.code.in_({code for code, _ in locators})
                )
            )
        }
        if locators
        else {}
    )
    pairs = [(sources[code], locator) for code, locator in locators if code in sources]
    current_ids = ids.copy()
    for code, locator in locators:
        if code == "table-of-context" and locator.startswith("asset/"):
            identity = locator.split("/", 2)[1]
            if identity.isascii() and identity.isdecimal() and len(identity) <= 18:
                ids.add(int(identity))
    query = (
        select(Asset)
        .options(joinedload(Asset.source_system), joinedload(Asset.asset_type))
        .where(
            or_(
                Asset.id.in_(ids),
                tuple_(
                    Asset.source_system_id, Asset.external_qualified_name.collate("C")
                ).in_(pairs),
            )
        )
        .order_by(Asset.id)
    )
    if lock:
        query = query.with_for_update(of=Asset).execution_options(
            populate_existing=True
        )
    return {
        asset.id: asset
        for asset in db.scalars(query)
        if asset.id in current_ids or global_asset_name(asset) in names
    }


def export(db: Session, model_id: int) -> bytes:
    # Export all published concepts in this model, independent of filters or diagram expansion.
    model = db.scalar(
        select(LogicalDataModel).where(
            LogicalDataModel.id == model_id, LogicalDataModel.status == "published"
        )
    )
    if not model:
        raise HTTPException(404, "Logical Data Model not found.")
    items = _items(db, model_id, False)
    assets = _assets(db, items, [], False)
    rows: dict[str, list[tuple[str, ...]]] = {"Entities": [], "Attributes": []}
    for (entity, attribute), item in items.items():
        if len(item.active) > 1:
            raise HTTPException(
                409,
                f"Resolve multiple physical mappings for {attribute or entity} before exporting.",
            )
        target = global_asset_name(assets[item.active[0]]) if item.active else ""
        codes = (
            (model.code, entity)
            if attribute is None
            else (model.code, entity, attribute)
        )
        rows["Entities" if attribute is None else "Attributes"].append(
            (*codes, item.record.name, target, "")
        )
    return workbook(rows)


def _error(
    entry: Entry,
    model: LogicalDataModel,
    item: Item | None,
    matches: list[Asset],
    duplicate: bool,
) -> str | None:
    # Blank cells preserve the current implementation. Removal always requires an explicit CLEAR.
    if entry.error:
        return entry.error
    if entry.model != model.code:
        return "Model code does not match the selected model."
    if item is None:
        return "Unknown or unpublished logical item."
    if duplicate:
        return "Duplicate logical item."
    if entry.action not in ("", "SET", "CLEAR"):
        return "Use SET, CLEAR or a blank action."
    if entry.action == "CLEAR" and entry.target:
        return "Empty global_asset_name when using CLEAR."
    if entry.action == "SET" and not entry.target:
        return "SET requires a global_asset_name."
    if len(item.active) > 1:
        return "Resolve multiple implementations in the link editor first."
    if not entry.target:
        return None
    if len(matches) != 1:
        return "Asset not found or global_asset_name is ambiguous."
    asset = matches[0]
    # Existing legacy links may round-trip unchanged, but cannot be newly assigned.
    if asset.id in item.active:
        return None
    if asset.status == "archived" or not asset.asset_type.is_active:
        return "Choose an available Asset."
    if entry.key[1] is None:
        if asset.asset_type.code not in ("table", "collection"):
            return "Expected a Table or Collection."
    elif asset.asset_type.code not in ("column", "field"):
        return "Expected a Column or Field."
    return None


def _apply(
    db: Session,
    model: LogicalDataModel,
    actor: User,
    changes: list[tuple[Item, int | None]],
) -> None:
    # Save the reviewed pairs in one transaction, retaining history and imported metadata.
    set_audit_actor(db, actor)
    for item, target in changes:
        record = item.record
        for link in item.links:
            link.status = "active" if link.asset_id == target else "retired"
        if target is not None and not any(
            link.asset_id == target for link in item.links
        ):
            db.add(
                LogicalEntityAssetMapping(logical_entity_id=record.id, asset_id=target)
                if isinstance(record, LogicalEntity)
                else LogicalAttributeAssetMapping(
                    logical_attribute_id=record.id, asset_id=target
                )
            )
        record.row_version += 1
    db.flush()
    # Record the operation against the same accountable domain as the interactive editor.
    subject = (
        AuditSubject("data_domain", str(model.data_domain_id), "primary")
        if model.data_domain_id
        else AuditSubject(
            "application_domain", str(model.application_domain_id), "primary"
        )
        if model.application_domain_id
        else AuditSubject("user", str(actor.id), "primary")
    )
    write_audit_event(
        db,
        AuditEvent(
            subjects=(subject,),
            category="business",
            operation="update",
            source="api",
            object_type="logical_data_model",
            object_id=str(model.id),
            description=f"Imported {len(changes)} physical mapping changes for model {model.id} from Excel.",
        ),
    )
    db.commit()


def review(
    db: Session, model_id: int, actor: User, content: bytes, token: str | None = None
) -> MappingExcelPreview:
    # Rebuild the same plan under locks at confirmation, including live contribution permission.
    lock = token is not None
    model = editable_model(db, actor, model_id, lock=lock, review=True)
    entries = parse(content)
    items = _items(db, model_id, lock)
    assets = _assets(db, items, entries, lock)
    by_name: dict[str, list[Asset]] = defaultdict(list)
    for asset in assets.values():
        by_name[global_asset_name(asset)].append(asset)
    counts = Counter(entry.key for entry in entries)
    changes: list[tuple[Item, int | None]] = []
    preview = MappingExcelPreview(rows=[], token=None)
    for entry in entries:
        item = items.get(entry.key)
        matches = by_name[entry.target]
        error = _error(entry, model, item, matches, counts[entry.key] > 1)
        current = assets[item.active[0]] if item and len(item.active) == 1 else None
        name = global_asset_name(current) if current else None
        target = entry.target or (None if entry.action == "CLEAR" else name)
        row = MappingExcelRow(
            sheet=entry.sheet,
            row=entry.row,
            concept=".".join(part for part in entry.key if part),
            current=name,
            target=target,
            result="Error",
            error=error,
        )
        if not error and item:
            if target == name:
                row.result = "Unchanged" if name else "Unmapped"
            else:
                row.result = "Cleared" if not target else "Updated" if name else "New"
                changes.append((item, matches[0].id if target else None))
        preview.rows.append(row)
    # Bind approval to the exact file, actor, model, logical revisions and resolved Asset identities.
    expiry = int(time.time()) + 900
    if token is not None:
        prefix = token.partition(".")[0]
        expiry = (
            int(prefix)
            if prefix.isascii() and prefix.isdecimal() and len(prefix) <= 12
            else 0
        )
    if changes and not any(row.error for row in preview.rows):
        payload = [
            "physical-mappings-v1",
            actor.id,
            model.id,
            model.row_version,
            expiry,
            hashlib.sha256(content).hexdigest(),
            [
                (item.record.id, item.record.row_version, item.active, target)
                for item, target in changes
            ],
            sorted(
                (a.id, a.updated_at.isoformat(), global_asset_name(a))
                for a in assets.values()
            ),
            [row.model_dump() for row in preview.rows],
        ]
        signature = hmac.new(
            encryption_key().get_secret_value().encode(),
            json.dumps(payload).encode(),
            hashlib.sha256,
        ).hexdigest()
        preview.token = f"{expiry}.{signature}"
    if token is None:
        return preview
    if (
        not preview.token
        or expiry <= time.time()
        or not hmac.compare_digest(token.encode(), preview.token.encode())
    ):
        raise HTTPException(
            409, "The preview expired or the file or catalogue changed. Preview again."
        )
    try:
        _apply(db, model, actor, changes)
    except (IntegrityError, StaleDataError) as exc:
        db.rollback()
        raise HTTPException(409, "Mappings changed. Preview again.") from exc
    except Exception:
        db.rollback()
        raise
    preview.token = None
    return preview
