# Data Use Contract revision and policy APIs

Use these APIs to compare [revisions](data-use-contract-odcs-persistence.md), validate policy changes and save drafts. A draft does not approve a Product or provision access. The owner assigned when the request was submitted retains review authority even if Product ownership changes.

## Routes

Existing `/api` aliases apply to every route below. All require the same signed-in
browser session as the original DUC APIs; existing CSRF protections also apply.

| Method and path | Result |
| --- | --- |
| `GET /data-use-contracts/{id}/revisions?offset=0&limit=25` | Descending revision-number history, total and pagination; limit 1–100. |
| `GET /data-use-contracts/{id}/revisions/{revision_id}` | Revision metadata and product-specific changes against its parent. |
| `GET /data-use-contracts/{id}/revisions/current` | The explicit current pointer; 404 when absent. |
| `GET /data-use-contracts/{id}/revisions/effective` | The explicit approved effective pointer; 404 when absent, 409 for an invalid non-approved pointer. |
| `GET /data-use-contracts/{id}/revisions/{revision_id}/odcs` | Complete, unchanged stored ODCS JSON. |
| `GET /data-use-contracts/{id}/odcs` | Complete ODCS JSON from the current revision, with no approved/effective fallback. |
| `GET /data-use-contracts/{id}/revisions/compare?from_revision_id=41&to_revision_id=44` | Semantic comparison of two revisions belonging to that DUC, including reverse comparisons. |
| `POST /data-use-contracts/{id}/revisions/validate` | Official and Table of Context validation, without persisting anything. |
| `POST /data-use-contracts/{id}/access-policies/validate` | Policy-only validation against the current bound projection, with parameterized WHERE previews. |
| `POST /data-use-contracts/{id}/revisions/drafts` | Append one validated immutable draft; 201 for creation, 200 for an identical replay or unchanged scope. |

Add `include_document=true` to revision detail/current/effective reads to include
ODCS, the typed policy document and bindings. Metadata includes revision ID/number,
parent, event type, snapshot state, user/agent author identity, UTC timestamps,
validation status, current/effective indicators, summary, content hash and grouped
product changes. A legacy row without a validation receipt is `not_validated`;
its content is never silently labelled valid because it happens to parse.
`valid` means validated at capture, not continuously revalidated against today's
catalogue. Stored approval state and ODCS's own `status` field are separate concepts.

A historical DUC without revisions returns an empty list and 404 for current,
effective and ODCS. No historical schema is synthesized.

## Official schema and Table of Context bindings

New submissions use [ODCS v3.2.0](data-use-contract-generation.md). Older v3.1.0 revisions use their original schema. A missing official validator returns
503; it never accepts a document through a placeholder. Read APIs do not require
an active validator.

The API wrapper uses `odcs_api_version`, but the standard document retains
`apiVersion`, `kind`, `schema`, `physicalName`, `logicalType`, `physicalType` and
other official spellings. The wrapper version and document `apiVersion` must both
agree: v3.2.0 for generated submissions, or retained v3.1.0 for existing revisions,
despite the standard schema's broader backward-compatible version enum.
Malformed or incorrectly renamed standard fields return official-layer errors.

Table of Context `bindings` live alongside ODCS, not as invented standard fields.
They join each ODCS schema object's stable string `id` to a Data Product and table
Asset, and each property's `id` to a column Asset. Every object/property must be
bound exactly once. Table IDs, property IDs and policy decisions cannot be
ambiguous duplicates within their Product/table scope. The supported catalogue target is a flat table/view and
column projection; nested object/array property mappings are rejected explicitly.
Limits include a 2 MB ODCS document, 500 bound tables and 2000 total bound columns.

Each binding supplies the catalogue's exact current `external_qualified_name`
and the effective inherited classification code. Missing qualified names remain
explicit nulls; no path is invented. `UNCLASSIFIED` is not automatically Public.
Physical names must match the bound catalogue Asset. Where a `native_type`
attribute exists, ODCS `physicalType` must match it. The official schema validates
logical type vocabulary; no unknown native type or source value is fabricated.
These checks read metadata only, not source data or connection credentials.

## Initial capture and draft request

New submissions now automatically capture committed requested Revision 1 as
described in the generation guide. The manual draft example below describes
explicit capture for a historical unversioned Proposed DUC: it requires the
original human requester and all product approvals still Pending.
Explicit null `expected_revision_id` means there
is no current revision; the field must not be omitted. The initial snapshot is a
`requested` event in `draft` state. It establishes the immutable original consumer
projection. It does not invent an ODCS schema for an already approved historical
contract.

This is an illustrative request for catalogue identities and paths that must
actually exist in the caller's contract:

```json
{
  "expected_revision_id": null,
  "idempotency_key": "9d7b4ff2-b85c-4ec4-ab55-6fcd0a5cd231",
  "odcs_api_version": "v3.1.0",
  "odcs_document": {
    "apiVersion": "v3.1.0",
    "kind": "DataContract",
    "id": "consumer-request-123",
    "version": "1.0.0",
    "status": "draft",
    "schema": [{
      "id": "orders",
      "name": "Orders",
      "physicalName": "orders",
      "physicalType": "table",
      "logicalType": "object",
      "properties": [{
        "id": "country",
        "name": "Country",
        "physicalName": "country",
        "logicalType": "string",
        "physicalType": "varchar(2)"
      }]
    }]
  },
  "bindings": [{
    "data_product_id": 7,
    "table_asset_id": 10,
    "odcs_object_id": "orders",
    "canonical_location": "mysql://source/warehouse/orders",
    "classification_code": "CONFIDENTIAL",
    "columns": [{
      "column_asset_id": 11,
      "odcs_property_id": "country",
      "canonical_location": "mysql://source/warehouse/orders/country",
      "classification_code": "CONFIDENTIAL"
    }]
  }],
  "policies": {
    "target": "mysql",
    "columns": [{
      "data_product_id": 7,
      "table_asset_id": 10,
      "column_asset_id": 11,
      "action": "include",
      "reason": "Required for the consumer's regional analysis"
    }],
    "row_filters": [],
    "product_conditions": [{"data_product_id": 7, "conditions": []}],
    "shared_conditions": []
  },
  "change_summary": "Capture the original reviewed consumer request"
}
```

For validation, send the same body without `idempotency_key` to
`/revisions/validate`. Every later draft supplies the current revision ID, a fresh
idempotency UUID, the complete current ODCS/bindings/policy snapshot and only the
intended owned-scope changes. Keep other products and shared terms unchanged.
Arrays are complete snapshots, not patch lists or deletion-by-omission shortcuts.

## Column exclusion

An assigned owner can replace their requested column's policy with:

```json
{
  "data_product_id": 7,
  "table_asset_id": 10,
  "column_asset_id": 11,
  "action": "exclude",
  "reason": "This use does not require the country identifier"
}
```

The owner can restrict a requested column but cannot include/mask a column that
the original consumer did not request for access. Tables/columns outside the
original request cannot be added by an owner. Original consumer masking, row
restrictions and product conditions cannot be weakened or replaced. Owners may
revise their own additional restrictions inside that original boundary; for
example, an owner-added mask on an originally included column can later return to
Include in a new draft. No permission is granted merely by saving that draft.

## Column masking

A mask carries only an approved identifier/version, validated data parameters,
required output type where the approved definition specifies one, and reason:

```json
{
  "data_product_id": 7,
  "table_asset_id": 10,
  "column_asset_id": 11,
  "action": "mask",
  "masking_policy_id": "redact",
  "masking_policy_version": "1",
  "parameters": {"replacement": "[REDACTED]"},
  "expected_output_type": "string",
  "reason": "The original value is not needed for analysis"
}
```

Use `redact` version `1` for a string replacement. The default replacement is `[REDACTED]`. Unknown policies and user-supplied SQL are rejected.

## Row filtering and readable previews

Use `source_system` for committed v3.2 reviews. Legacy profiles include `mysql` and `databricks`. Supported operators are
`eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `in`, `not_in`, `is_null`, `is_not_null`,
`and` and `or`. Older stored flat predicates using `ge`/`le` remain readable;
new API requests use `gte`/`lte`. Filters have at most 100 nodes and 8 levels.
Comparisons use stable column IDs and named parameter data, not user SQL.
Membership requires a nonempty list; null checks take no parameter. The declared
column ID list must exactly match the predicate's referenced set.

```json
{
  "filter_id": "a3f3992d-043b-452d-ab8e-d0e5fc621faf",
  "data_product_id": 7,
  "table_asset_id": 10,
  "predicate": {
    "op": "and",
    "arguments": [
      {"op": "eq", "column_asset_id": 11, "parameter": "region"},
      {"op": "gte", "column_asset_id": 12, "parameter": "minimum"}
    ]
  },
  "referenced_column_asset_ids": [11, 12],
  "parameters": {"region": "NL", "minimum": 100},
  "reason": "Restrict use to the reviewed regional population"
}
```

Use the existing `filter_id` when modifying a filter. Removing or changing an
owner-added filter is distinguishable from adding a new one. A policy-only
request has `expected_revision_id` and the complete `policies` object. Its result
sets `official_status` to `not_run` because it does not validate a new document.
A preview for the example above is:

```json
{
  "filter_id": "a3f3992d-043b-452d-ab8e-d0e5fc621faf",
  "data_product_id": 7,
  "table_asset_id": 10,
  "where_preview": "WHERE (`country` = :p0 AND `amount` >= :p1)",
  "parameters": {"p0": "NL", "p1": 100}
}
```

Names come from validated catalogue Assets and are quoted with escaped backticks.
Parameter slots are generated by the backend. Literal values are returned as
separate data. The preview checks the source, table and column relationships. Treat the WHERE string as a readable explanation. Submit the structured predicate as the policy.

## Comparison example

```text
GET /data-use-contracts/123/revisions/compare?from_revision_id=41&to_revision_id=44
```

An exclusion appears under stable IDs, rather than an array index:

```json
{
  "data_product_id": 7,
  "tables": [{
    "table_asset_id": 10,
    "changes": [],
    "columns": [{
      "column_asset_id": 11,
      "changes": [{
        "change_type": "include_to_exclude",
        "field": "access_policy",
        "before": {"action": "include"},
        "after": {"action": "exclude"},
        "actor": {"user_id": 8, "agent_id": null},
        "reason": "This use does not require the country identifier"
      }]
    }]
  }]
}
```

The snippet abbreviates the complete before/after policy objects returned by the
API. Comparisons detect table/column additions/removals, logical and physical
types, canonical locations, access-action transitions, masking definitions and
parameters, filter additions/removals/modifications, usage conditions and captured
classification obligations. Results are ordered by Product/Table/Column IDs and
field names. Array reordering alone produces no change; JSON Boolean and numeric
parameter types remain distinct. Filter UUIDs identify modifications.

For non-adjacent comparisons, product changes use the retained product-scope
author/reason where available, not the last unrelated DUC event's actor. Unknown
removed-scope or shared-field provenance is null rather than guessed. Legacy
revisions without validated bindings return `complete: false` and limitations;
only known policy changes and an explicitly unmapped schema change can be
reported. Missing historical type/location/classification metadata is never
presented as an actual removal or filled from today's catalogue. An unchanged
approval event can therefore have no content changes even if its comparison is
partial.

## Product-scope authorization and errors

An owner assigned Product 7 in the DUC can change Product 7's pending scope. Owning
Product 7 today, being a Data Domain Owner, being the requester of another scope,
or being an administrator is not an implicit override. An unrelated signed-in
person can read this history under the existing catalogue rule but receives 403
for a mutation. Completed approvals and implemented contracts cannot receive
these owner draft changes. A rejection elsewhere never becomes an approval
because another owner saved a draft.

Checks cover enabled actor, DUC visibility, copied assignment, table membership,
column membership, allowed operation and expected current revision. Shared ODCS
metadata/conditions and other products' content must be retained. Actual asset
mapping/containment joins establish target membership; names alone never do.

| Status | Meaning |
| --- | --- |
| 401 | Existing browser authentication failed. |
| 403 | Unassigned owner, forbidden product/shared change, disabled service actor or unauthorized request expansion. |
| 404 | Missing contract/revision or absent current/effective pointer. |
| 409 | Stale/inconsistent current revision, reused idempotency key with a different body, or an invalid effective pointer. |
| 422 | Official-schema violation or actionable Table of Context target, binding, classification, mask or filter error. |
| 503 | No usable official validator; no document or draft is accepted. |

Official and Table of Context errors include `layer`, `code`, `path` and `message` in
`detail`; transport validation retains FastAPI's `loc`/`type`/`msg` shape. Messages
do not echo rejected parameter/document values. OpenAPI documents these error
forms and all typed request/response models.

## Transactions, retries and audit

The service locks the DUC before selecting current history with a locking read.
Approval assignments are also refreshed using locking reads, so a waiting draft
cannot rely on a Pending decision from an earlier view of the contract.
The supplied expected ID must equal both the actual latest row and the DUC's
current pointer. An identical retry finds its actor/contract-bound receipt under
the same lock and returns the original revision even if the expected parent is
now historical. It rechecks current actor/assignment/operation authority. Reusing
the key for a different normalized request returns 409. Different requests racing
on one parent cannot both write: one succeeds and the other is stale.

A new request whose semantic content is unchanged returns the current revision
instead of appending an accidental duplicate. Such an unchanged result creates
no receipt or key reservation; a later retry against changed state must refresh
its expected revision. Drafts are immutable after insert;
all changes append another snapshot. Idempotency keys, payload hashes, validation
receipts and scope bindings are written before the immutable row is flushed.
Receipts are event-specific and are not inherited by a later persistence helper
call. Revision allocation, policy/context storage, current pointer and shared
audit receipts commit together; failure rolls the transaction back. No effective,
implemented or individual decision pointers are advanced by these APIs.

Existing fingerprints remain compatible for legacy policies: newly optional stored
column reasons and grouped-filter fields are omitted when absent, preserving the
old JSON encoding. New grouped filters retain their stable UUID, AST, parameter
data, reason and server-supplied author alongside the original flat format.

## Owner approval

[Revisioned owner review](data-use-contract-owner-workflow.md) now commits
Product-scoped addendums and extends existing approval/rejection/admin-override
resources with expected revision IDs and idempotency keys. Approvals also confirm
the Product fingerprint. Approval creates its own immutable event; the final
required approval event itself becomes effective.

## Detail UI capabilities and exports

`GET /data-use-contracts/{id}` adds `data_products[].can_edit_scope` (default false).
The detail service computes this capability with the existing copied-assignment
authorization policy, a pending Product approval, proposed Contract and current
ODCS revision. The catalogue Product's replacement owner acquires no authority.
The UI additionally requires the selected revision to be current; historical
snapshots are read-only. Existing mutation authorization remains authoritative.

See the [API examples](data-use-contract-ui.md#components-and-api-use) for review and validation.

## Immutable YAML and server-managed document metadata

Detailed revision responses (`include_document=true`) include `odcs_yaml`, the stored YAML used by the UI viewer and exports. Summary responses omit the artifact. A missing legacy artifact is unavailable rather than regenerated by the client.

New revisions set ODCS `version` to the allocated revision number as a string. Status maps to `draft`, `proposed`, `rejected` or approved `active`; these fields are server-owned. Full-snapshot drafts and consumer amendments must retain the current document's version/status when submitting proposed changes. The server rejects attempts to change those labels directly and assigns the next labels only after checked validation. Retry the exact original body/key for an idempotent replay; fetch current metadata before a new request.

Fingerprint version 3 excludes only these managed labels from access terms. Existing version-2 decisions remain verifiable against their original immutable scope. Each successful new event has a distinct document/hash/YAML artifact, even when its operational policy comparison has no differences. Same-family Asset sharing preserves separate Product-scoped bindings and owner decisions.
