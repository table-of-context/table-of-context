"""Collection workbook links use the same governance services as interactive edits."""

from collections import Counter

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.business_terms import logical_mapping_service, reference_service
from app.business_terms import service as terms
from app.business_terms.logical_mapping_schemas import BusinessLogicalUpdate
from app.business_terms.models.term import BusinessTerm
from app.glossaries.repository import reference_visibility_clause
from app.logical_data_models.model import (
    BusinessAttributeLogicalAttributeMapping,
    BusinessObjectLogicalEntityMapping,
    LogicalAttribute,
    LogicalEntity,
)
from app.logical_data_models.representation_options import (
    logical_option,
    published_concepts,
)
from app.relationships import service as relationships
from app.relationships.models.relationship_type import RelationshipType
from app.relationships.schemas import RelationshipCreate
from app.users.model import User

from .model import ExcelImportRow
from .schemas import ImportIssue, ImportSummary, StagedValidation
from .settings import excel_settings
from .workbook import (
    COLLECTION_COLUMNS,
    KINDS,
    MAPPINGS,
    REFERENCES,
    RELATIONS,
    CellValues,
    fail,
    identity_payload,
    signed,
)


def link_rows(
    db: Session, glossary_id: int, actor: User, native: dict[int, str], manager: bool
) -> list[CellValues]:
    # Only local subjects and readable sources belong to this Collection's export.
    limit = excel_settings().max_rows
    rows: list[CellValues] = []
    names = dict(native)
    references = db.scalars(
        select(BusinessTerm)
        .where(
            BusinessTerm.glossary_id == glossary_id,
            BusinessTerm.referenced_business_concept_id.is_not(None),
            reference_visibility_clause(actor),
        )
        .options(joinedload(BusinessTerm.referenced_concept))
        .order_by(BusinessTerm.id)
        .limit(limit + 1)
    )
    for ref in references:
        source = ref.effective_concept
        if not manager and not source.published_revision_id:
            continue
        names[ref.id] = source.name
        rows.append(
            dict(
                sheet=REFERENCES,
                reference_id=str(ref.id),
                source_id=str(source.id),
                source_name=source.name,
                kind=source.kind,
                local_definition=ref.reference_definition or None,
            )
        )

    # Relationship visibility and direction follow the normal Collection relationship page.
    for state in ["draft", "published"] if manager else ["published"]:
        page = relationships.list_glossary_relationships(
            db,
            glossary_id,
            actor,
            direction="outgoing",
            state=state,
            type_id=None,
            subject_query=None,
            object_query=None,
            offset=0,
            limit=limit + 1,
        )
        if page.total > limit:
            fail("row_limit", "Too many relationships to export.", 413)
        for link in page.items:
            if link.subject_term_id not in names:
                continue
            rows.append(
                dict(
                    sheet=RELATIONS,
                    subject=str(link.subject_term_id),
                    subject_name=names[link.subject_term_id],
                    type_id=str(link.relationship_type_id),
                    type_name=link.type_label,
                    target=str(link.object_term_id),
                    target_name=link.object_name,
                    critical=str(link.is_critical).lower(),
                    state=link.state,
                )
            )

    # Match the published logical level in bulk, including multiple existing representations.
    for attr in (False, True):
        mapping = (
            BusinessAttributeLogicalAttributeMapping
            if attr
            else BusinessObjectLogicalEntityMapping
        )
        target = LogicalAttribute if attr else LogicalEntity
        column = (
            BusinessAttributeLogicalAttributeMapping.logical_attribute_id
            if attr
            else BusinessObjectLogicalEntityMapping.logical_entity_id
        )
        query = (
            published_concepts(attr)
            .add_columns(mapping.business_term_id)
            .join(mapping, column == target.id)
            .where(
                mapping.status == "active", mapping.business_term_id.in_(names.keys())
            )
            .order_by(mapping.id)
            .limit(limit + 1)
        )
        for logical_id, name, _, model_id, _, _, subject in db.execute(query):
            rows.append(
                dict(
                    sheet=MAPPINGS,
                    subject=str(subject),
                    subject_name=names[subject],
                    model_id=str(model_id),
                    logical_id=str(logical_id),
                    logical_name=name,
                )
            )
    if len(rows) + len(native) > limit:
        fail("row_limit", "Collection exceeds the configured workbook row limit.", 413)
    for row in rows:
        row["identity_token"] = link_token(glossary_id, row)
    return rows


def link_token(glossary_id: int, values: CellValues) -> str:
    # Existing links are evidence, never implicit replacements or deletions.
    title = values["sheet"] or ""
    return signed(
        [
            glossary_id,
            title,
            *[
                values.get(key) or ""
                for key in COLLECTION_COLUMNS[title]
                if key != "identity_token"
            ],
        ]
    )


def identity(value: str | None) -> int:
    # IDs must fit the catalogue's integer identity columns.
    if (
        not value
        or len(value) > 10
        or not value.isascii()
        or not value.isdecimal()
        or not 0 < int(value) <= 2147483647
    ):
        raise HTTPException(
            422, "Enter a positive catalogue ID or a defined local key where supported."
        )
    return int(value)


def verify_copy(rows: list[ExcelImportRow], visible: list[CellValues]) -> None:
    # Each signed source identity must still be readable and current, even at confirmation.
    available = Counter(v["identity_token"] for v in visible)
    for row in rows:
        v = row.original
        source = int(v["copy_from"] or "")
        token = v.get("identity_token")
        expected = (
            signed(identity_payload(source, v))
            if v["sheet"] in KINDS
            else link_token(source, v)
        )
        if not token or available[token] < 1 or token != expected:
            fail(
                "copy_identity",
                f"{v['sheet']} row {v['excel_row']} is missing, duplicated, changed or no longer readable. Use a fresh Collection export.",
            )
        available[token] -= 1


def prepare_copy(db: Session, destination: int, rows: list[ExcelImportRow]) -> None:
    # Give every local record a fresh key, including references. Never reuse a missing endpoint by numeric ID.
    source = int(rows[0].original["copy_from"] or "")
    keys: dict[str, str] = {}
    for row in rows:
        v = row.original
        if original := v.get("term_id") or v.get("reference_id"):
            keys[original] = f"@copy-{original}"

    # Resolve each source predicate through its stable key, not its label or a coincidentally equal ID.
    types = db.scalars(
        select(RelationshipType).where(
            RelationshipType.glossary_id.in_([source, destination])
        )
    )
    sources: dict[str, str] = {}
    targets: dict[str, str] = {}
    for relation in types:
        if relation.glossary_id == source:
            sources[str(relation.id)] = relation.key
        if relation.glossary_id == destination and relation.state == "active":
            targets[relation.key] = str(relation.id)

    for row in rows:
        v = row.values
        title = v["sheet"]
        v["identity_token"] = None
        if title in KINDS:
            # Preserve owner, lifecycle, ordered properties and editable content. Archived records cannot be revived by copying.
            if v.get("archived") == "true":
                fail(
                    "archived_copy",
                    f"{title} row {v['excel_row']} is archived. Remove it and its links before copying.",
                )
            v["key"] = keys.get(v.get("term_id") or "")
            for field in (
                "term_id",
                "owner_name",
                "row_version",
                "revision_id",
                "archived",
            ):
                v[field] = None
        elif title == REFERENCES:
            v["key"] = keys.get(v.get("reference_id") or "")
            v.update(reference_id=None, source_name=None, kind=None)
            if v.get("local_definition"):
                fail(
                    "reference_context",
                    f"Virtual References row {v['excel_row']} has a local definition. Copying local context is unsupported.",
                )
        else:
            # Keep authoritative logical IDs. Local relationship endpoints must both be in this export.
            v.update(subject=keys.get(v.get("subject") or ""), subject_name=None)
            if title == MAPPINGS:
                v["logical_name"] = None
            else:
                key = sources.get(v.get("type_id") or "")
                v.update(
                    target=keys.get(v.get("target") or ""),
                    target_name=None,
                    type_key=key,
                    type_id=targets.get(key or ""),
                    type_name=None,
                    state=None,
                )


def validate_links(
    db: Session,
    glossary_id: int,
    actor: User,
    staged: list[ExcelImportRow],
    summary: ImportSummary,
    native: dict[int, str],
) -> None:
    # Resolve workbook-local references independently of tab order.
    keys: dict[str, str] = {}
    counts = Counter(row.values.get("key") for row in staged)
    seen: set[tuple[str, ...]] = set()
    # Resolve local keys against the reviewed destination before checking dependent links.
    matched: dict[str, str] = {}
    skipped: set[str] = set()
    for row in staged:
        key = row.values.get("key")
        if (
            key
            and row.validation.get("match_version")
            and row.validation.get("term_id")
        ):
            matched[key] = str(row.validation["term_id"])
            if row.validation.get("duplicate_policy") == "skip":
                skipped.add(key)
    needs_snapshot = any(
        row.values.get("sheet") not in KINDS
        and (row.values.get("identity_token") or matched)
        for row in staged
    )
    visible = link_rows(db, glossary_id, actor, native, True) if needs_snapshot else []
    existing = Counter(row["identity_token"] for row in visible)

    # A repeat import may contain existing links. Only identical assertions are unchanged.
    def assertion(values: CellValues):
        fields = (
            ("subject", "model_id", "logical_id")
            if values.get("sheet") == MAPPINGS
            else ("subject", "type_id", "target")
        )
        return (
            values.get("sheet"),
            *(values.get(field) for field in fields),
            (values.get("critical") or "false").lower(),
        )

    assertions = {assertion(v) for v in visible}
    for row in sorted(
        staged, key=lambda item: item.values.get("sheet") in (RELATIONS, MAPPINGS)
    ):
        v = row.values
        title = v.get("sheet") or ""
        key = v.get("key")
        plan = (
            StagedValidation.model_validate(row.validation)
            if title in KINDS
            else StagedValidation(outcome="new")
        )
        if title in KINDS:
            setattr(summary, plan.outcome, getattr(summary, plan.outcome) - 1)
        else:
            summary.total += 1
        try:
            if key and (
                not key.startswith("@")
                or len(key) < 2
                or counts[key] != 1
                or v.get("term_id")
                or v.get("reference_id")
            ):
                raise HTTPException(
                    422, "Use a unique @key on a new concept or virtual reference only."
                )
            if title in KINDS:
                if key:
                    keys[key] = KINDS[title]
            elif v.get("identity_token"):
                token = link_token(glossary_id, v)
                if token != v["identity_token"] or not existing[token]:
                    raise HTTPException(
                        409,
                        "This read-only link changed or was duplicated. Download a fresh export.",
                    )
                existing[token] -= 1
                plan.outcome = "unchanged"
            elif title in (RELATIONS, MAPPINGS) and any(
                v.get(field) in matched for field in ("subject", "target")
            ):
                # A skipped concept cannot acquire a new relationship or mapping as a side effect.
                resolved = dict(v)
                for field in ("subject", "target"):
                    endpoint = v.get(field) or ""
                    if endpoint in matched:
                        resolved[field] = matched[endpoint]
                if any(v.get(field) in skipped for field in ("subject", "target")):
                    plan.outcome = "unchanged"
                    plan.issues.append(
                        ImportIssue(
                            code="skipped_existing",
                            message="Skipped link because a referenced record was skipped.",
                            severity="warning",
                        )
                    )
                elif assertion(resolved) in assertions:
                    plan.outcome = "unchanged"
                else:
                    validate_new_link(db, glossary_id, actor, resolved, keys, seen)
                if (
                    row.validation.get("outcome") == "unchanged"
                    and plan.outcome == "new"
                ):
                    raise HTTPException(
                        409, "The existing link changed. Review a fresh workbook."
                    )
            else:
                validate_new_link(db, glossary_id, actor, v, keys, seen)
        except HTTPException as error:
            plan.outcome = "conflict" if error.status_code == 409 else "invalid"
            plan.issues.append(
                ImportIssue(code="collection_link", message=str(error.detail))
            )
        row.validation = plan.model_dump(mode="json")
        setattr(summary, plan.outcome, getattr(summary, plan.outcome) + 1)


def validate_new_link(
    db: Session,
    glossary_id: int,
    actor: User,
    v: CellValues,
    keys: dict[str, str],
    seen: set[tuple[str, ...]],
) -> None:
    # New rows specify IDs or local keys. Descriptive fields are populated exclusively by export.
    title = v["sheet"] or ""
    if any(
        v.get(field)
        for field in (
            "reference_id",
            "source_name",
            "kind",
            "local_definition",
            "subject_name",
            "type_name",
            "target_name",
            "state",
            "logical_name",
        )
    ):
        raise HTTPException(
            422, "Leave descriptive and protected fields blank on new links."
        )
    subject = v.get("subject") or ""
    if title == REFERENCES:
        source = terms.readable_term(db, identity(v.get("source_id")), actor)
        terms.require_active(source)
        if (
            source.is_imported
            or source.kind == "business_term"
            or source.glossary_id == glossary_id
        ):
            raise HTTPException(
                422,
                "Choose an authoritative Object or Attribute from another Collection.",
            )
        if db.scalar(
            select(BusinessTerm.id).where(
                BusinessTerm.glossary_id == glossary_id,
                BusinessTerm.referenced_business_concept_id == source.id,
            )
        ):
            raise HTTPException(422, "This virtual reference already exists.")
        if key := v.get("key"):
            keys[key] = source.kind
        pair = (title, str(source.id))
    else:
        # Local subjects must be manageable. Relationship targets can be readable external concepts.
        if subject in keys:
            kind = keys[subject]
        else:
            term = terms.readable_term(db, identity(subject), actor)
            if term.glossary_id != glossary_id or term.kind == "business_term":
                raise HTTPException(
                    422, "Select an Object or Attribute in this Collection."
                )
            terms.require_manage(db, term, actor)
            terms.require_active(term)
            kind = term.kind
            subject = str(term.id)
        if title == MAPPINGS:
            option = logical_option(
                db, identity(v.get("logical_id")), kind == "business_attribute"
            )
            if option.model_id != identity(v.get("model_id")):
                raise HTTPException(
                    422,
                    "Choose a published concept in the specified Logical Data Model.",
                )
            if (
                subject not in keys
                and logical_mapping_service.read_editor(
                    db, actor, int(subject)
                ).logical_count
            ):
                raise HTTPException(
                    422,
                    "Use the mapping editor to change existing logical representations.",
                )
            # A logical target can represent only one business concept at this level.
            attribute = kind == "business_attribute"
            mapping = (
                BusinessAttributeLogicalAttributeMapping
                if attribute
                else BusinessObjectLogicalEntityMapping
            )
            column = (
                BusinessAttributeLogicalAttributeMapping.logical_attribute_id
                if attribute
                else BusinessObjectLogicalEntityMapping.logical_entity_id
            )
            selected = (title, kind, str(option.id))
            if selected in seen or db.scalar(
                select(mapping.id).where(
                    column == option.id, mapping.status == "active"
                )
            ):
                raise HTTPException(
                    422, "This logical concept already has a business link."
                )
            seen.add(selected)
            pair = (title, subject)
        else:
            if v.get("copy_from"):
                # Missing types and endpoints are row errors so the entire copy stays atomic.
                if not v.get("target"):
                    raise HTTPException(
                        422,
                        "The relationship target must be included in the exported Collection.",
                    )
                if not v.get("type_id"):
                    raise HTTPException(
                        422,
                        f"Missing active destination relationship type: {v.get('type_key')}.",
                    )
            type_id = identity(v.get("type_id"))
            relation = db.get(RelationshipType, type_id)
            if (
                not relation
                or relation.glossary_id != glossary_id
                or (v.get("copy_from") and relation.key != v.get("type_key"))
                or relation.state != "active"
            ):
                raise HTTPException(
                    422, "Choose an active relationship type in this Collection."
                )
            if (v.get("critical") or "false").lower() not in ("true", "false"):
                raise HTTPException(422, "Critical must be true or false.")
            target = v.get("target") or ""
            if target not in keys:
                other = terms.readable_term(db, identity(target), actor)
                terms.require_active(other)
                target = str(other.id)
            if subject == target and not relation.allow_self:
                raise HTTPException(
                    422, "This relationship type does not allow self links."
                )
            if subject not in keys and target not in keys:
                relationships.validate_assertion(db, term, type_id, int(target), actor)
            pair = (title, subject, str(type_id), target)
    if pair in seen:
        raise HTTPException(
            422, "Duplicate reference, relationship or mapping in this workbook."
        )
    seen.add(pair)


def apply_links(
    db: Session,
    glossary_id: int,
    actor: User,
    rows: list[ExcelImportRow],
    keys: dict[str, int],
    created: list[int],
) -> None:
    # Resolve new reference IDs first so both mapping and relationship rows can use them.
    def resolve(value: str | None) -> int:
        # Only validated keys enter this transaction.
        return keys[value] if value and value in keys else identity(value)

    # Process only the link rows. Each service joins the same transaction as the native concepts.
    for row in sorted(rows, key=lambda item: item.values.get("sheet") != REFERENCES):
        v = row.values
        title = v.get("sheet")
        if title in KINDS or row.validation["outcome"] != "new":
            continue
        if title == REFERENCES:
            ref = reference_service.create_reference(
                db, glossary_id, identity(v.get("source_id")), actor, commit=False
            )
            created.append(ref.id)
            if key := v.get("key"):
                keys[key] = ref.id
        elif title == RELATIONS:
            relationships.create_relationship(
                db,
                resolve(v.get("subject")),
                RelationshipCreate(
                    relationship_type_id=identity(v.get("type_id")),
                    object_term_id=resolve(v.get("target")),
                    is_critical=(v.get("critical") or "").lower() == "true",
                ),
                actor,
                commit=False,
            )
        elif title == MAPPINGS:
            subject = resolve(v.get("subject"))
            editor = logical_mapping_service.read_editor(db, actor, subject)
            if editor.logical_count:
                raise HTTPException(
                    409, "A logical mapping already exists. Review a fresh export."
                )
            logical_mapping_service.update_link(
                db,
                actor,
                subject,
                BusinessLogicalUpdate(
                    version=editor.version,
                    logical_model_id=identity(v.get("model_id")),
                    logical_concept_id=identity(v.get("logical_id")),
                ),
                expected_glossary_id=glossary_id,
                commit=False,
            )
