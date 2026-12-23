# Tags API and permissions

See [Tags and tagging](tags.md) to organize records and find related data.

## API

Every endpoint requires the existing human session authentication dependency.
The routes below are registered at `/tags`; the existing `/api` mount exposes
identical `/api/tags` aliases with the same dependencies and policies.

| Method | Path                                                   | Result                                                  |
| ------ | ------------------------------------------------------ | ------------------------------------------------------- |
| GET    | `/tags`                                                | Search/page global definitions                          |
| POST   | `/tags`                                                | Create global definition (201)                          |
| GET    | `/tags/{id}`                                           | Read definition                                         |
| PATCH  | `/tags/{id}`                                           | Update definition                                       |
| DELETE | `/tags/{id}`                                           | Delete definition and its assignments (204)             |
| GET    | `/tags/{id}/assignments`                               | Page accessible, existing assigned entities             |
| GET    | `/tags/entities/{entity_type}/{entity_id}`             | Page entity Tags                                        |
| POST   | `/tags/entities/{entity_type}/{entity_id}`             | Assign existing active Tag (201)                        |
| GET    | `/tags/entities/{entity_type}/{entity_id}/permissions` | Backend assignment decision and authorized scope labels |
| PATCH  | `/tags/entities/{entity_type}/{entity_id}`             | Atomically replace a reviewed selection                 |
| DELETE | `/tags/entities/{entity_type}/{entity_id}/{tag_id}`    | Remove assignment (204)                                 |

Definition searches accept `search` and optional `is_active`. Paged Tag APIs use
`offset >= 0`, `1 <= limit <= 100` (default 25), and `{items, total}` responses.
Definition search matches name, slug and description with literal wildcard handling.
Assignments accept only `{"tag_id": 12}`; they cannot create definitions, nominate
another assigning User or supply a domain as authority. Duplicate definitions or
assignments and attempts to assign inactive Tags return 409. Missing references
return 404, invalid input returns 422, and unauthorized edits return 403.

Use the identifier of the exact catalogue record you want to tag.

## Validation and persistence

Names are trimmed and limited to 100 characters. Slugs are trimmed, lowercased,
and whitespace/underscore/hyphen runs become one hyphen; the result must contain
only ASCII letters, digits and internal hyphens (maximum 120 characters).
Optional colors use `#RRGGBB` and normalize to lowercase. Descriptions are optional
and limited to 500 characters. When updating a Tag, omit fields to keep their current values or send an explicit null to clear an optional field.

## Who can change Tags?

Administrators manage the shared vocabulary. To add or remove a Tag on a record, you need permission for that record. An integration grant alone does not provide it.

- For Business Terms and Glossaries, visibility and the Glossary’s Data Domain determine which records you can manage.
- For Data Products and Use Cases, check the relevant domain responsibilities and applicable functional ownership.
- For an Asset, custody in the source’s Application Domain can extend to child Application Domains. Governance rights in the source’s exact Data Domain can allow tagging without allowing other Asset edits.
- For Critical Data Elements, check the designation scope below.

Data Domain responsibilities do not transfer to child Data Domains. For details see [Roles and responsibilities](roles-and-responsibilities.md).

## Filtering

Existing list routes `/business-terms`, `/glossaries`, `/use-cases`, `/data-products`,
`/data-products/discovery` and `/assets` accept `tag_ids=1,2&tag_match=all`.
Repeated parameters (`tag_ids=1&tag_ids=2`) are also supported. At most 100 positive
IDs are accepted and duplicates are removed. `all` is the default; `any` matches at
least one requested Tag. Unknown Tag IDs match no assignment. Inactive Tags still
participate in historical searches because deactivation preserves assignments.

`filtering.tag_predicate` uses SQL subqueries, grouping and distinct Tag counts for
all-match. It never materializes the catalogue or multiplies entity rows through
joins. Existing authorization predicates, search/sort/pagination and response
shapes remain intact. Paged totals include the Tag predicate; existing Data Product
catalogue-wide facets retain their established global semantics.

## Removing a Tag

Deactivating a Tag preserves existing assignments. Deleting a Tag removes its assignments. The audit history records who changed the Tag or assignment and when.

## Critical Data Element tagging

Administrators manage enterprise designations. Domain Owners, Lead Data Stewards and Stewards can tag designations in their own Data Domain. Custody of a related Asset does not grant this permission. Retired designations keep their Tags and are read-only.

See [Critical Data Elements](critical-data-elements-ui.md).
