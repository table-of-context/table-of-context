# Business Glossary and Business Layer Excel import/export

Excel editing reuses the existing Business Term revision, ownership and publication
services. Export and preview never change Terms. Commit applies the entire reviewed
workbook in one transaction, retaining stable Term IDs and existing relationships,
Tags, CDE designations and other dependencies. Missing rows never delete Terms.
Taxonomy import remains a separate, unchanged workflow.

## Business Layer Collection workbooks

Open a Collection and choose **Objects & attributes → Add / import → Import / Export**.
Choose **Export Collection to Excel** to edit existing records or **Import Collection
from Excel → Download Excel template** to start with an empty workbook. Keep the signed export intact when transferring records. The Glossary menu exports native Business Terms only.

| Worksheet | How to use it |
| --- | --- |
| Business Objects | Enter the Object name, definition, status, owner email and optional properties. Keep exported IDs for updates. |
| Business Attributes | Follow the same rules for Attributes. Keep each existing concept on its original sheet. |
| Relationships | Add a local subject, an active Relationship Type ID from this Collection, a target and optional Critical flag. New relationships are drafts. |
| Logical Model Mappings | Link an unmapped concept to an available published Logical Entity for an Object or Logical Attribute for an Attribute. Include the Logical Model ID. |
| Virtual References | Supply the authoritative Object or Attribute ID from another readable Collection. The source retains ownership and meaning. |
| Instructions | Check editable fields and lifecycle rules before uploading. |
| Reference Data | Leave the hidden Collection identity, signature and status values intact. |

To connect new rows, assign a unique **Local Key** such as `@customer` to a new
Object and `@number` to a new Attribute. Enter those keys as the subject and target
in **Relationships** and supply the numeric Relationship Type ID. A new virtual
reference can also have a local key. Use numeric concept IDs for existing records.
Keys are temporary and apply only to this workbook.

The last three data sheets accept additions. Existing links are signed and
read-only. Use the catalogue editors to replace or remove them. Exports include
readable virtual references, outgoing draft or published relationships visible
to the exporter, and active mappings to published logical concepts. A new
relationship on a published subject opens a working draft for review.

Validation identifies each worksheet and Excel row. Correct concept fields in
the wizard or fix links and keys in Excel and upload again. The row limit covers
all five data sheets together. Review before committing. A rejected write rolls
back the entire workbook. The receipt counts workbook rows, while its ID lists
contain business concept identities only.

## Matching new rows by name

Choose how to handle a new row that matches a native record in the destination Glossary or Collection. The optional upload query parameter is `duplicate_policy`. Signed edits still match by ID.

| Dialog choice | Parameter | Effect on matches |
| --- | --- | --- |
| Stop on duplicates (default) | `strict` | Block the entire workbook until conflicts are resolved. |
| Skip existing | `skip` | Leave the matched record and its revision unchanged. Show it as Skipped and count it as unchanged in the receipt. Links using its local key are skipped too. |
| Update existing by name | `update` | Preview definition and property changes. Preserve spelling, owner and status. Blank fields retain existing values. An explicit `[]` clears properties. |

Matching trims surrounding whitespace and ignores case and accents. Only one active record of the same kind can match. Ambiguous names, duplicate rows within the workbook, wrong kinds and stale matches block confirmation. Unique new rows follow the usual creation rules. The server rechecks identities and revisions at commit.

Collection copies can skip duplicates. **Import as new** cannot update existing records by name. When updating by name, local keys can resolve to existing records. Identical links remain unchanged. Other link proposals still require normal validation and cannot replace mappings.

## API workflow

Paths below are backend paths; use the deployment's normal `/api` proxy prefix
where applicable. All operations require an authenticated, enabled User.

| Method | Path under `/glossaries/{glossary_id}` | Purpose |
| --- | --- | --- |
| GET | `/export/excel` | Download all readable Terms, independently of UI pagination |
| GET | `/import-template/excel` | Download an empty, glossary-bound template |
| GET | `/excel-import-options` | Read authorized deployment upload, row and expiry limits |
| POST | `/excel-imports` | Multipart `file` upload; return 201 with staged validation |
| GET | `/excel-imports/{import_id}` | Review session; `offset=0&limit=100`, maximum 500 |
| PATCH | `/excel-imports/{import_id}/rows/{row_id}` | Correct staged fields and revalidate the workbook |
| GET | `/excel-imports/{import_id}/errors/excel` | Download original rows plus an Errors worksheet |
| POST | `/excel-imports/{import_id}/commit` | Revalidate and atomically apply the reviewed proposal |

For Collection workbooks append `?collection=true` to export, template and
multipart upload requests. The session retains its worksheet context for review,
correction, error downloads and commit. The default contract uses Business Terms.
**Update existing** is the default and enforces the original Collection binding.
Select **Import as new** on the destination upload to copy a signed Collection
export (append `&import_as_new=true` to the Collection upload only). The server
checks source visibility and protected identities again at commit. Copies receive
new IDs. Names must be unique even within the same Collection. Relationships
start as drafts and use the destination's active type with the same stable key.
Include both endpoints. Owners must be available and authorized. Logical targets
and authoritative references must remain accessible and valid. Resolve conflicts
before committing. Archived concepts and references with local definitions
cannot be copied. The entire workbook must pass validation.

Downloads follow existing glossary read permissions. Managers receive the current
working revision where one exists; readers receive published content instead of
private working changes. Upload, remediation and commit require the glossary's
existing exact-domain management authority. A session belongs exclusively to its
original uploader, even when another administrator can manage the glossary.
Authority is checked again on every operation and at commit.

For example, using the application's normal authentication headers/cookies:

```bash
curl "$BASE/glossaries/12/export/excel" -b cookies.txt -o glossary.xlsx
curl -i "$BASE/glossaries/12/excel-imports" -b cookies.txt \
  -F 'file=@glossary.xlsx;type=application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
curl "$BASE/glossaries/12/excel-imports/$IMPORT_ID" -b cookies.txt
curl -X PATCH "$BASE/glossaries/12/excel-imports/$IMPORT_ID/rows/$ROW_ID" \
  -b cookies.txt -H 'Content-Type: application/json' -H 'If-Match: "1"' \
  -d '{"owner_email":"steward@example.test"}'
curl -X POST "$BASE/glossaries/12/excel-imports/$IMPORT_ID/commit" \
  -b cookies.txt -H 'If-Match: "2"'
```

Use the actual `ETag` returned by upload, GET or remediation, rather than assuming
these example versions. Missing `If-Match` returns 428, stale session versions 412.
Term concurrency conflicts and blocking validation return 409 without Term changes.
Review the updated session after a rejected commit. Expired sessions return 410;
another uploader's or glossary's session returns 404.

Validation contains total/new/updated/unchanged/invalid/conflict counts and
paginated rows with original values, current staged values, proposed field changes,
and stable issue codes with field names and readable explanations. PATCH accepts
`name`, `definition`, `status`, `owner_email` or `properties` (a list of
`{"name":"...","value":"..."}` objects). Dependent duplicate checks are rerun
across all staged rows. Original values and technical identities cannot be patched.
Alternatively, correct the workbook and upload a new session.

Commit returns counts and Term IDs, the import UUID and a durable
`audit_record:<id>` receipt. Repeating commit on the same unexpired committed
session returns its original result without duplicates. GET also returns
`commit_result`. A different upload is a new operation, not an idempotency retry.

## Glossary workbook contract

The workbook contains **Business Terms**, **Instructions**, and hidden **Reference
Data** sheets. Keep the headers and reference metadata. Start with a fresh export
or template from the target glossary; workbooks are signed for that glossary.

| Column | Contract |
| --- | --- |
| Business Term ID | Immutable internal integer. Blank uses the selected name policy |
| Business Term Name | Required; existing model's 255-character limit |
| Definition | Existing editable meaning; maximum 65,535 UTF-8 bytes |
| Status | `draft` or `published`; dropdown supplied |
| Owner Email | Editable User identity; never matched by display name |
| Owner Name | Informational only; changes are ignored with a warning |
| Properties JSON | Repeatable existing Term properties; JSON array of name/value objects |
| Row Version | Hidden/protected concurrency metadata |
| Revision ID | Hidden/protected editing revision identity |
| Archived | Protected archive state; archived Terms are read-only |
| Identity Token | Hidden signature binding the protected row metadata |

The model has no separate Description attribute. Unrepresented attributes are
preserved. IDs cannot move Terms across glossaries. Duplicate IDs, staged duplicate
names, unresolved name conflicts and protected metadata edits block commit. Name
conflict detection is conservative about case and accents. Signed metadata is
validated server-side; worksheet locking is not an authorization control.

For existing rows, blank Owner Email preserves ownership; new rows require an
existing owner. Email matching trims whitespace, ignores case and requires exactly
one existing User. Unknown or ambiguous addresses are rejected. Users are never
created. The existing model does not enforce email uniqueness, so ambiguity must
be remediated outside import. Existing owner reassignment remains administrator-only;
non-administrators creating Terms must select themselves under existing rules.

Blank Status retains an existing row's editing-revision status; new rows default
to `draft`. Publication uses existing authority and validators. Saving a published
Term as Draft opens/updates a private working revision; it does not unpublish the
public revision. Existing validation permits an empty Definition; Excel does not
impose a different publication policy. Pending relationship or Product–Term
additions/removals must be reviewed in the normal editor before Excel publication,
because the workbook does not represent those proposals.

Blank or absent Properties JSON preserves existing properties. `[]` explicitly
clears them. Existing property count/length validation applies. There is no bulk
deletion, archiving, glossary move or relationship editing.

## Security, bounds and retention

Only `.xlsx` is accepted. Formula cells, macros, external links, embedded objects,
unexpected ZIP parts, malformed XML, XML entities, unsupported sheets/columns and
unbounded expanded archives are rejected. Generated workbooks encode every
user-controlled string as literal text, including formula-like strings in reports.
Excel cells cannot exceed 32,767 characters; exports that cannot represent source
content fail clearly rather than truncate it. Oversized glossaries also fail as a
whole; exports never silently omit the tail of a glossary.

| Environment setting | Default | Allowed range |
| --- | --- | --- |
| `GLOSSARY_EXCEL_MAX_UPLOAD_BYTES` | 10 MiB | 1 KiB–50 MiB |
| `GLOSSARY_EXCEL_MAX_EXPANDED_BYTES` | 64 MiB | 1 KiB–256 MiB |
| `GLOSSARY_EXCEL_MAX_ROWS` | 5,000 | 1–20,000 |
| `GLOSSARY_EXCEL_SESSION_HOURS` | 24 | 1–168 |

Source content, workbook expansion and raw multipart uploads are bounded before
processing. ZIP parts must be stored or use Deflate compression. The XML
preflight rejects DTDs and limits each part to 64 levels and
1,000,000 elements. Worksheet rows are limited to 64 columns, including sparse
cells and informational sheets. The Business Terms sheet also has its own column
contract. Export uses bulk revision/property/User loading. Preview inserts staged
rows in bounded batches; review responses are paginated. Commit locks current
glossary content and rechecks row versions, User identities, scope and lifecycle
authority before using existing services with caller-owned transactions.

Original ZIP files are never stored. Original and remediated cell values are stored
until expiry and cleanup; normal content-free audit records and aggregate receipts
survive cleanup. Uploads opportunistically remove expired sessions. Schedule this
command hourly to enforce retention during idle periods:

```bash
cd server
uv run python -m scripts.purge_excel_imports --database-name "$DB_NAME" --confirm
```

The command requires the exact configured database name and removes only expired
session payloads in bounded batches. It never deletes Terms or audit history.
Changing the application's encryption/signing key invalidates older workbooks;
download a fresh export if signatures no longer validate.

## Table of Context UI

The Glossary's Business Terms toolbar provides **Import / Export** beside **Add
business term**. Readers can export; managers can also open the existing taxonomy
import or the four-step Excel workflow. Upload and Validate stage proposals only.
Review shows server-provided changes, resolved owners, warnings and publication
requests. **Import changes** is the only action that commits catalogue changes.
Complete displays the server receipt and refreshes the glossary's Terms and counts.
