# Critical Data Elements API

## Scope, integrity and retention

A domain designation has a required existing Domain reference; enterprise scope
uses NULL. These are independent records: an enterprise designation neither replaces
nor propagates into domain designations. Any readable Term may be designated in
more than one domain; authority is evaluated against the designation's domain,
while Term read visibility is checked independently.

A Term can have only one designation in each scope. Retirement preserves the designation, so it does not free the same scope for a duplicate.

Select enabled users when naming an Owner or Steward. Naming someone on a designation does not change that person’s permissions.

Record a justification before submitting a designation. Approval and retirement retain the actor and time in UTC. Retirement keeps the history available. To designate a different Term or scope, create a separate designation.

## Authorization and lifecycle

You must be signed in and able to see the underlying Term. Private records you cannot access and missing records both return 404. Being named as the CDE Owner or Steward does not by itself grant edit access.

| Action | Enterprise | Domain |
| --- | --- | --- |
| Read | Enabled reader with Term visibility | Enabled reader with Term visibility |
| Create/update | Administrator | Administrator or exact-domain Owner, Lead Steward, Steward |
| Approve | Administrator | Administrator or exact-domain Owner/Lead Steward |
| Retire | Administrator | Administrator or exact-domain Owner/Lead Steward |
| Reactivate to proposal | Administrator | Administrator or exact-domain Owner, Lead Steward, Steward |

Domain decisions reuse `policy.has_domain_responsibility` and the existing
`GOVERNANCE_ROLES`/`PUBLICATION_ROLES`, rather than adding a parallel CDE RBAC system.
Approval and retirement are formal governance decisions, analogous to publishing
or archiving a Business Term. Domain hierarchy does not inherit these permissions.
No new approval permission or role assignments are needed. Asset Custodian grants
and accountability metadata do not authorize CDE writes.

Allowed lifecycle transitions are PROPOSED → APPROVED, PROPOSED → RETIRED,
APPROVED → RETIRED, and RETIRED → PROPOSED. Creation always proposes. Approval
records the actual actor and UTC timestamp. Retirement preserves earlier approval
metadata where applicable. Reactivation clears approval and retirement metadata;
it requires a fresh approval, while existing audit receipts retain prior decisions.
Approved records may receive authorized editable-metadata changes; this iteration
adds no revision or automatic reapproval workflow for those edits. Retired records
must be reactivated before metadata edits.

PATCH cannot accept status, scope, Term, creator, timestamps, approval fields or
row_version. Lifecycle operations have dedicated endpoints. Every mutation after
creation requires `If-Match`. A missing token returns 428, a malformed token 400 and a stale token 412. Invalid transitions and duplicate designations return 409. Invalid input returns 422. Writes and
existing audit receipts commit or roll back together. Audit stores actors, changed
field names and safe numeric references, not justification/impact content.

## API and examples

Routes are available both unprefixed and under the standard `/api` alias:

- GET/POST `/api/critical-data-elements`
- GET/PATCH `/api/critical-data-elements/{id}`
- POST `/api/critical-data-elements/{id}/approve`
- POST `/api/critical-data-elements/{id}/retire`
- POST `/api/critical-data-elements/{id}/reactivate`
- GET `/api/business-terms/{id}/critical-data-elements`

Listing returns `items`, `total`, `offset`, `limit`; default size is 25, maximum 100.
Order is most recently updated, then ID descending. It supports `business_term_id`,
`data_domain_id`, `enterprise_only`, `criticality`, `status`, `owner_id`, `steward_id`,
`review_date` (exact), `review_date_from` and `review_date_to` (inclusive).
`enterprise_only=true` explicitly selects SQL NULL; false selects domain scopes;
omission selects both. Do not send the string `null` as a domain ID. Contradictory
enterprise/domain filters or reversed date ranges return 422. The Term relationship
endpoint is paginated too. Eager Term/Domain summaries keep query count bounded.

With an authenticated administrator cookie, create an enterprise designation using
an actual readable Term ID:

```http
POST /api/critical-data-elements
Content-Type: application/json

{
  "business_term_id": 12,
  "data_domain_id": null,
  "criticality": "CRITICAL",
  "justification": "Inaccurate values would compromise regulatory reporting.",
  "business_impact": "Late or incorrect reporting and remediation effort.",
  "review_date": "2027-01-15"
}
```

An administrator or authorized domain Steward can create a domain designation:

```http
POST /api/critical-data-elements
Content-Type: application/json

{
  "business_term_id": 12,
  "data_domain_id": 3,
  "criticality": "HIGH",
  "justification": "Customer decisions depend on a reliable interpretation.",
  "owner_id": 7,
  "steward_id": 9
}
```

IDs above are illustrative, not seed identities. These writes return 201, a
PROPOSED representation and `ETag: "1"`. An authorized decision-maker then uses:

```http
POST /api/critical-data-elements/42/approve
If-Match: "1"
```
