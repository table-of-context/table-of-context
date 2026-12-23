"""Collection workbooks exercise real HTTP staging, publication and canonical links."""

from io import BytesIO

import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from app.business_terms.models.term import BusinessTerm
from app.core.database.session import engine
from app.glossaries.excel.model import ExcelImport
from app.glossaries.excel.workbook import MIME
from app.glossaries.model import Glossary
from app.relationships.models.relationship_type import RelationshipType
from tests.glossaries.excel.test_glossary_excel import modify
from tests.logical_data_models.test_logical_links_mysql import Catalogue
from tests.logical_data_models.test_logical_links_mysql import catalogue as catalogue

pytestmark = pytest.mark.skipif(
    engine.dialect.name != "postgresql"
    or not (engine.url.database or "").endswith("_test"),
    reason="requires isolated PostgreSQL",
)


def test_collection_round_trip(catalogue: Catalogue):
    # A new Collection can import a complete set of connected concepts in one transaction.
    c = catalogue
    collection = Glossary(
        name="Workbook",
        domain_id=c.model.data_domain_id,
        glossary_owner_id=c.actor.id,
        description="",
        is_collection=True,
    )
    c.db.add(collection)
    c.db.flush()
    relation = RelationshipType(
        glossary_id=collection.id,
        key="related",
        label="Related",
        created_by_id=c.actor.id,
        updated_by_id=c.actor.id,
    )
    c.db.add(relation)
    c.db.commit()
    base = f"/glossaries/{collection.id}"
    template = c.client.get(base + "/import-template/excel?collection=true")
    assert template.status_code == 200

    def populate(book):
        # Keys connect newly allocated IDs across all five data worksheets.
        assert book.sheetnames == [
            "Business Objects",
            "Business Attributes",
            "Relationships",
            "Logical Model Mappings",
            "Virtual References",
            "Instructions",
            "Reference Data",
        ]
        for title, name, key in [
            ("Business Objects", "Customer", "@customer"),
            ("Business Attributes", "Identifier", "@id"),
        ]:
            book[title].append(
                [
                    None,
                    name,
                    "Meaning",
                    "draft",
                    c.actor.email,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    key,
                ]
            )
        book["Relationships"].append(
            ["@customer", None, relation.id, None, "@id", None, True]
        )
        book["Logical Model Mappings"].append(
            ["@customer", None, c.model.id, c.entity.id]
        )
        book["Logical Model Mappings"].append(["@id", None, c.model.id, c.attribute.id])
        book["Virtual References"].append(
            [None, c.business.id, None, None, None, "@ref"]
        )

    def upload(data):
        # Route through multipart parsing to verify the selected contract is enforced.
        return c.client.post(
            base + "/excel-imports?collection=true",
            files={"file": ("collection.xlsx", data, MIME)},
        )

    data = modify(template.content, populate)
    assert (
        c.client.post(
            base + "/excel-imports", files={"file": ("wrong.xlsx", data, MIME)}
        ).status_code
        == 422
    )
    staged = upload(data)
    assert staged.status_code == 201, staged.text
    assert staged.json()["summary"]["new"] == 6, staged.text
    assert not c.db.scalar(
        select(BusinessTerm.id).where(BusinessTerm.glossary_id == collection.id)
    )
    result = c.client.post(
        base + "/excel-imports/" + staged.json()["id"] + "/commit",
        headers={"If-Match": staged.headers["etag"]},
    )
    assert result.status_code == 200, result.text
    assert result.json()["created"] == 6
    # Re-export should preserve the two kinds, both levels of mapping and the local reference.
    export = c.client.get(base + "/export/excel?collection=true")
    assert export.status_code == 200, export.text
    replay = upload(export.content)
    assert replay.json()["summary"]["unchanged"] == 6, replay.text
    plain = load_workbook(BytesIO(c.client.get(base + "/export/excel").content))
    assert plain["Business Terms"].max_row == 1
    # A changed read-only link blocks the batch and retains its real worksheet coordinate.
    invalid = upload(
        modify(
            export.content, lambda b: setattr(b["Relationships"]["E2"], "value", "999")
        )
    )
    assert invalid.json()["summary"]["conflict"] == 1
    report = c.client.get(
        base + "/excel-imports/" + invalid.json()["id"] + "/errors/excel"
    )
    book = load_workbook(BytesIO(report.content))
    assert book["Relationships"]["E2"].value == "999"
    assert "Relationships" in book["Errors"]["B2"].value


def test_collection_update_and_isolation(catalogue: Catalogue):
    # Existing signed records keep their kind and published identity across edits.
    c = catalogue
    base = f"/glossaries/{c.business.glossary_id}"
    template = c.client.get(base + "/import-template/excel?collection=true").content

    def stage(data):
        # Exercise the same signed template and endpoint as the Collection wizard.
        return c.client.post(
            base + "/excel-imports?collection=true",
            files={"file": ("test.xlsx", data, MIME)},
        )

    def commit(staged):
        # Only commit the exact proposal returned by preview.
        return c.client.post(
            base + "/excel-imports/" + staged.json()["id"] + "/commit",
            headers={"If-Match": staged.headers["etag"]},
        )

    def add(book):
        # The sheet alone determines whether a new concept is an Attribute.
        book["Business Attributes"].append(
            [None, "Account number", "Original", "published", c.actor.email]
        )

    initial = stage(modify(template, add))
    receipt = commit(initial)
    assert receipt.status_code == 200, receipt.text
    term_id = receipt.json()["created_ids"][0]
    export = c.client.get(base + "/export/excel?collection=true").content

    def edit(book):
        # Keep a single exported Attribute so unrelated catalogue rows are left untouched.
        sheet = book["Business Attributes"]
        for index in range(sheet.max_row, 1, -1):
            if sheet.cell(index, 1).value != str(term_id):
                sheet.delete_rows(index)
        book["Business Objects"].delete_rows(2, 20)
        sheet["C2"] = "Revised definition"

    updated = stage(modify(export, edit))
    assert updated.json()["summary"]["updated"] == 1, updated.text
    assert commit(updated).status_code == 200
    c.db.expire_all()
    term = c.db.get(BusinessTerm, term_id)
    assert (
        term
        and term.kind == "business_attribute"
        and term.definition == "Revised definition"
    )
    # Concurrent writes and cross-Collection uploads cannot overwrite an accepted update.
    assert stage(modify(export, edit)).json()["summary"]["conflict"] == 1
    assert (
        c.client.post(
            f"/glossaries/{c.private_business.glossary_id}/excel-imports?collection=true",
            files={"file": ("wrong.xlsx", template, MIME)},
        ).status_code
        == 422
    )
    c.actor = c.reader
    assert stage(template).status_code == 403


def test_invalid_collection_links_block_all_changes(catalogue: Catalogue):
    # Unresolved subjects, repeated local keys and unavailable types must be visible before commit.
    c = catalogue
    base = f"/glossaries/{c.business.glossary_id}"
    template = c.client.get(base + "/import-template/excel?collection=true").content

    def populate(book):
        # One valid concept cannot be saved independently of the invalid proposals.
        book["Business Objects"].append(
            [None, "Valid concept", "Meaning", "draft", c.actor.email]
        )
        for title in ["Business Objects", "Business Attributes"]:
            book[title].append(
                [
                    None,
                    title,
                    "Meaning",
                    "draft",
                    c.actor.email,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    "@duplicate",
                ]
            )
        book["Logical Model Mappings"].append(
            ["@unknown", None, c.model.id, c.entity.id]
        )
        book["Virtual References"].append([None, c.business.id])
        book["Relationships"].append(
            [c.business.id, None, "invalid", None, c.business_attribute.id]
        )

    staged = c.client.post(
        base + "/excel-imports?collection=true",
        files={"file": ("invalid.xlsx", modify(template, populate), MIME)},
    )
    assert staged.json()["summary"]["invalid"] == 5, staged.text
    assert staged.json()["summary"]["new"] == 1
    result = c.client.post(
        base + "/excel-imports/" + staged.json()["id"] + "/commit",
        headers={"If-Match": staged.headers["etag"]},
    )
    assert result.status_code == 409
    assert not c.db.scalar(
        select(BusinessTerm.id).where(BusinessTerm.name == "Valid concept")
    )


def test_copy_signed_collection(catalogue: Catalogue):
    # Copies keep approved content and predicates, but never adopt the source identities.
    c = catalogue

    def collection(name: str):
        # Both Collections share a domain, with independent relationship vocabularies.
        g = Glossary(
            name=name,
            description="",
            glossary_owner_id=c.actor.id,
            domain_id=c.model.data_domain_id,
            is_collection=True,
        )
        c.db.add(g)
        c.db.flush()
        return g

    source = collection("Journal source")
    dest = collection("Journal copy")

    def add_type(g: Glossary):
        # Labels can differ between Collections, so only the predicate key can match.
        rel = RelationshipType(
            glossary_id=g.id,
            key="part_of",
            label=g.name,
            created_by_id=c.actor.id,
            updated_by_id=c.actor.id,
        )
        c.db.add(rel)
        c.db.commit()
        return rel

    rel = add_type(source)

    def stage(g: Glossary, data: bytes, copy: bool = True):
        # Exercise the multipart transport, including the default binding check.
        path = f"/glossaries/{g.id}/excel-imports?collection=true"
        return c.client.post(
            path + ("&import_as_new=true" if copy else ""),
            files={"file": ("copy.xlsx", data, MIME)},
        )

    def commit(g: Glossary, response):
        # Confirm only the proposal just reviewed.
        return c.client.post(
            f"/glossaries/{g.id}/excel-imports/{response.json()['id']}/commit",
            headers={"If-Match": response.headers["etag"]},
        )

    def populate(book):
        # A local relationship must point to the copied Object, not the original.
        book["Business Objects"].append(
            [
                None,
                "Journal",
                "Résumé – owner's ledger",
                "draft",
                c.actor.email,
                None,
                None,
                None,
                None,
                None,
                None,
                "@journal",
            ]
        )
        book["Business Attributes"].append(
            [
                None,
                "Amount",
                "Debit",
                "draft",
                c.actor.email,
                None,
                None,
                None,
                None,
                None,
                None,
                "@amount",
            ]
        )
        book["Relationships"].append(
            ["@amount", None, rel.id, None, "@journal", None, True]
        )

    template = c.client.get(
        f"/glossaries/{source.id}/import-template/excel?collection=true"
    ).content
    first = commit(source, stage(source, modify(template, populate), False))
    assert first.status_code == 200, first.text
    data = c.client.get(f"/glossaries/{source.id}/export/excel?collection=true").content
    assert stage(dest, data, False).status_code == 422
    # Neither a modified identity nor a missing predicate can be silently imported.
    tampered = modify(
        data, lambda b: setattr(b["Business Objects"]["A2"], "value", "9999")
    )
    assert stage(dest, tampered).status_code == 422
    missing = stage(dest, data)
    assert missing.json()["summary"]["invalid"] == 1, missing.text
    assert "part_of" in missing.text
    # Discard the failed preview before staging another file under the upload quota.
    c.db.delete(c.db.get_one(ExcelImport, missing.json()["id"]))
    c.db.commit()
    other = add_type(dest)
    proposal = stage(dest, data)
    assert proposal.json()["summary"]["new"] == 3, proposal.text
    assert not c.db.scalar(
        select(BusinessTerm.id).where(BusinessTerm.glossary_id == dest.id)
    )
    receipt = commit(dest, proposal)
    assert receipt.status_code == 200, receipt.text
    assert set(receipt.json()["created_ids"]).isdisjoint(first.json()["created_ids"])
    result = load_workbook(
        BytesIO(
            c.client.get(f"/glossaries/{dest.id}/export/excel?collection=true").content
        )
    )
    link = list(result["Relationships"].values)[1]
    assert (link[0], link[2], link[4], link[6], link[7]) == (
        result["Business Attributes"]["A2"].value,
        str(other.id),
        result["Business Objects"]["A2"].value,
        "true",
        "draft",
    )
    assert result["Business Objects"]["C2"].value == "Résumé – owner's ledger"
    # Same-Collection copies must pass the same duplicate-name protections.
    conflict = stage(source, data)
    assert conflict.json()["summary"]["invalid"] >= 2, conflict.text


def test_collection_name_matches_and_local_links(catalogue: Catalogue):
    # Repeating a connected workbook must not create duplicate concepts or duplicate links.
    c = catalogue
    dest = Glossary(
        name="Duplicate review",
        domain_id=c.model.data_domain_id,
        glossary_owner_id=c.actor.id,
        description="",
        is_collection=True,
    )
    c.db.add(dest)
    c.db.flush()
    rel = RelationshipType(
        glossary_id=dest.id,
        key="related",
        label="Related",
        created_by_id=c.actor.id,
        updated_by_id=c.actor.id,
    )
    c.db.add(rel)
    c.db.commit()
    base = f"/glossaries/{dest.id}/excel-imports"
    template = c.client.get(
        f"/glossaries/{dest.id}/import-template/excel?collection=true"
    ).content

    def populate(book):
        # Both endpoints use local keys and must retain the first import's IDs.
        for sheet, name, key in [
            ("Business Objects", "Journal", "@j"),
            ("Business Attributes", "Amount", "@a"),
        ]:
            book[sheet].append(
                [None, name, "Original", "draft", c.actor.email, *([None] * 6), key]
            )
        book["Relationships"].append(["@a", None, rel.id, None, "@j", None, True])

    data = modify(template, populate)
    for policy, counts in [
        ("strict", (3, 0, 0)),
        ("skip", (0, 0, 3)),
        ("update", (0, 1, 2)),
    ]:
        response = c.client.post(
            base + f"?collection=true&duplicate_policy={policy}",
            files={"file": ("test.xlsx", data, MIME)},
        )
        assert response.status_code == 201, response.text
        staged = response.json()
        assert staged["status"] == "ready", response.text
        receipt = c.client.post(
            base + "/" + staged["id"] + "/commit",
            headers={"If-Match": response.headers["etag"]},
        )
        assert receipt.status_code == 200, receipt.text
        assert (
            tuple(receipt.json()[k] for k in ["created", "updated", "unchanged"])
            == counts
        )
        data = modify(
            data,
            lambda book: setattr(book["Business Attributes"]["C2"], "value", "Changed"),
        )
