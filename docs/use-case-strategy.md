# Use Case strategic assessments

Strategic importance is a manual governance assessment, separate from individual
quantitative and qualitative Business Value benefits. No benefit calculation or AI
context draft assigns strategic importance. A Use Case without financial benefits
can be Critical; a valuable financial benefit does not imply Critical importance.

## Classification and controlled motivations

| Importance | Meaning | Justification |
| --- | --- | --- |
| Critical | Essential to critical operations, regulatory obligations or major enterprise objectives; failure could cause severe consequences. | Required, nonblank |
| High | Major contribution to important objectives, transformation initiatives or competitive differentiation. | Required, nonblank |
| Medium | Meaningful improvements without being essential to enterprise strategic execution. | Optional |
| Low | Localized improvements or operational convenience. | Optional |
| NULL | Not yet assessed; no formal classification has been assigned. | Optional |

The registered `strategic_driver` catalogue contains:

| Stable code | Display name |
| --- | --- |
| `regulatory_compliance` | Regulatory & Compliance |
| `operational_resilience` | Operational Resilience |
| `financial_performance` | Financial Performance |
| `customer_experience` | Customer Experience |
| `risk_management` | Risk Management |
| `strategic_transformation` | Strategic Transformation |
| `competitive_advantage` | Competitive Advantage |

Multiple motivations are persisted in `use_case_strategic_driver`, with a unique
Use Case/driver pair and foreign keys. Standard APIs cannot create arbitrary
motivations. The controlled catalogue can be extended deliberately through a later
schema/API change. Selected motivations and justification may exist without an
importance classification; the importance badge still says **Not yet assessed**.

## API contract

Existing endpoints retain their core request/response contracts:

- `POST /use-cases`: optional `strategic_importance`, `strategic_drivers`,
  `strategic_justification`; omitted strategy remains NULL/empty/unassessed.
- `PUT /use-cases/{id}`: existing core fields remain required. Omitted strategic
  fields preserve the saved assessment. A supplied High/Critical classification
  must include a valid justification; use PATCH to change a subset of an assessment.
- `PATCH /use-cases/{id}`: partial core or strategic updates. Omission preserves
  existing values; `strategic_importance: null` clears classification,
  `strategic_drivers: []` clears motivations, `strategic_justification: null`
  clears optional text. Null driver lists and null required core fields are rejected.
- `GET /use-cases/{id}` and `GET /use-cases`: include strategic fields and
  response-only UTC `strategic_assessed_at`, `strategic_assessed_by_user_id` and
  `strategic_assessed_by` using the existing User identity contract.
- `GET /use-cases/strategic-drivers`: registered ID, code and display name options.

List filters accept repeated `strategic_importances` (including `unclassified`),
`strategic_drivers`, `domain_ids`, `statuses` and `types`. Values are **OR within
each dimension, AND across dimensions**. Ordinary search also matches strategic
justification and driver code/name. The same predicates apply before counts and
pagination, using EXISTS for driver matching to avoid duplicate rows/counts.

Example: `GET /use-cases?strategic_importances=critical&strategic_importances=high&strategic_drivers=risk_management&domain_ids=2&statuses=active&types=defensive`.

MCP search accepts the same strategic importance/driver lists alongside its
existing query/domain/status/owner/product filters. Existing tool names and
response fields remain; strategy is additive. Native agent detail includes the
same saved strategy rather than inferring it from benefits.

The API rejects unknown importance/driver codes, duplicate driver selections and
caller-supplied assessment identities/timestamps. The shared operation validates
the merged assessment for PATCH and legacy PUT omissions. Invalid High/Critical
justification cannot be introduced by clearing text in a partial update. The
database constraint also protects High/Critical justification from invalid SQL writes.

## Authority, attribution and audit

The existing domain edit policy is authoritative: administrators, the Data Domain
functional owner, or users holding Steward, Lead Data Steward or Data Domain Owner
responsibility in the exact Data Domain can maintain strategic assessments.
Being the Use Case Owner alone does not add editing authority. Ownership transfer
and moving domains keep their existing checks; no additional role gains access.

The enabled authenticated human editor is the assessor. Public readers cannot
write. Human MCP callers retain the same permissions. Independent agents may
continue permitted ordinary creation, but cannot make human strategic assessments
or impersonate their issuer; external applications do not acquire Use Case write
rights from this feature.

Importance, driver-set or normalized justification changes update the UTC
assessment time and assessor in the same save transaction. Unrelated edits,
unchanged form submissions and reordered drivers do not update assessment time.
Clearing an existing assessment retains the fact that the editor reassessed it.
Deleting an assessor sets the reference to NULL while retaining the assessment;
the detail page reports an unavailable assessor rather than fabricating one.

Existing session audit receipts track strategic classification, assessor IDs and
association changes. Justification content is not copied to audit; only its field
name is retained under the established content-safe audit policy.

## UI scope

Create/Edit reuse the existing form, select and error conventions. Drivers are a
keyboard-operable checkbox multi-select; High/Critical visibly require a reason.
Server failures preserve the full draft. The detail card displays textual
classification, motivations, justification, date and actual assessor, separately
from Business Value. The strategic-assessment phase preserved the overview; the subsequent [portfolio overview](use-case-overview.md) now presents those saved fields with benefits and dependency exposure.

Validation evidence and exact commands are recorded in
[the validation report](use-case-strategy-validation.md).
