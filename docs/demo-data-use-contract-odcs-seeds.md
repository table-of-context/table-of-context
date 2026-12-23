# ODCS Data Use Contract example

Open a request and compare the requested and approved columns. Review exclusions, masks and row filters before interpreting what consumers may access.

[Load the demo catalogue](demo-data.md) · [Explore this workflow](data-use-contracts.md)

## Scenarios and policies

| Stable scenario key | Events after the original request | Final state |
| --- | --- | --- |
| `single-standard-a`, `single-standard-b` | One owner approval | Approved |
| `exclude-column` | Exclude an actual column; approve | Approved |
| `exclude-table` | Exclude every requested column of one actual table; approve | Approved |
| `mask-column` | Apply reviewed `redact` version `1`; approve | Approved |
| `mask-and-minimise` | Exclude a column; redact an included string column; approve | Approved |
| `row-filter-a`, `row-filter-b` | Add a structured table restriction; approve | Approved |
| `multi-independent` | Owner A excludes then approves; B filters, excludes and approves | Approved |
| `multi-restricted` | A redacts and approves; B filters and approves | Approved |
| `multi-standard` | Two independently accountable owners approve | Approved |
| `multiple-addendums` | Exclude → Include → redact → filter → approve | Approved |
| `pending-owner` | A excludes and approves; B filters but has not approved | Proposed |
| `owner-rejected` | Exclude; reject with a reason | Rejected |
| `pending-amendment` | Both approve; consumer requests narrower Product usage terms | Proposed, previous effective declaration retained |
| `expanded-approved-01` through `expanded-approved-12` | One owner approval per request; four reuse Customer data, others broaden coverage | Approved |
| `expanded-pending-owner` | Await the selected Product Owner's first decision | Proposed |
| `expanded-pending-amendment` | Owner approves; consumer requests narrower Product usage terms | Proposed, previous effective declaration retained |
| `expanded-owner-rejected` | Owner rejects the requested scope with a reason | Rejected |

Selection is deterministic by Data Domain, Product name, environment, major and
identity. It prefers distinct owners/domains and different sources when available.
The main multi-owner examples never collapse two Products owned by the same
person. Real catalogues may expose only MySQL; the seed does not manufacture a
Unity deployment to claim diversity. Insufficient independent owners, string
columns or multi-table scope stops the seed before new requests.

Initial projections are Include. Whole-table exclusion uses the existing UI/backend
meaning: exclude all requested output columns, while retaining the original
requested schema. Masks use only `redact/1`, a fixed string replacement and string
output. Filters use an actual requested column and the reviewed `is_not_null`
predicate; the explanation names that real field. They are table policies, not
projection actions. The WHERE text is derived by the existing renderer. No claim
about Dutch customers, email addresses or other business fields is made when the
actual selected schema does not contain those fields.
DAP restrictions use only the `source_system` metadata-preview profile; they do
not qualify for a MySQL-only or Databricks-only filter profile.

The fixed v1 demonstration period is **2026-11-01 through 2027-10-31**. All events
retain their real creation/approval timestamps. Existing Use Case names inform
purposes and justifications; no extra Use Cases or people are invented.
