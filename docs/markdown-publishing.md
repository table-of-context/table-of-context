# Markdown publishing for AI agents

[Documentation index](README.md) · [Server](../server/README.md)

Table of Context generates a live, read-only Markdown view of its existing metadata.
Start at `/llms.txt`, follow `/markdown/index.md`, browse categories, and follow
entity relationship links. No separate metadata storage, migration, background
synchronization, or persistent cache is involved.

Use these read-only links for discovery. For authenticated tool calls and agent credentials,
see [MCP discovery](mcp.md). For the meaning of confidentiality labels, see
[Classifications](classifications.md).

## Endpoints

| Category | Index | Detail |
|---|---|---|
| Application Domains | `/markdown/application-domains/index.md` | `/markdown/application-domains/{id}.md` |
| Source systems | `/markdown/source-systems/index.md` | `/markdown/source-systems/{id}.md` |
| Data Domains | `/markdown/domains/index.md` | `/markdown/domains/{id}.md` |
| Data Products | `/markdown/data-products/index.md` | `/markdown/data-products/{id}.md` |
| Use Cases | `/markdown/use-cases/index.md` | `/markdown/use-cases/{id}.md` |
| Glossaries | `/markdown/glossaries/index.md` | `/markdown/glossaries/{id}.md` |
| Business Terms | `/markdown/business-terms/index.md` | `/markdown/business-terms/{id}.md` |
| Data Assets | `/markdown/data-assets/index.md` | `/markdown/data-assets/{id}.md` |
| Critical Data Elements | `/markdown/critical-data-elements/index.md` | `/markdown/critical-data-elements/{id}.md` |
| Tags | `/markdown/tags/index.md` | `/markdown/tags/{id}.md` |
| Classifications | `/markdown/classifications/index.md` | `/markdown/classifications/{id}.md` |
| Use Case Activities | `/markdown/use-case-activities/index.md` | `/markdown/use-case-activities/{id}.md` |
| Logical Data Models | `/markdown/logical-data-models/index.md` | `/markdown/logical-data-models/{id}.md` |
| Logical Entities | `/markdown/logical-entities/index.md` | `/markdown/logical-entities/{id}.md` |
| Logical Attributes | `/markdown/logical-attributes/index.md` | `/markdown/logical-attributes/{id}.md` |
| Logical Data Types | `/markdown/logical-data-types/index.md` | `/markdown/logical-data-types/{id}.md` |
| Logical Relationships | `/markdown/logical-relationships/index.md` | `/markdown/logical-relationships/{id}.md` |
| Logical Attribute Pairs | `/markdown/logical-relationship-attribute-pairs/index.md` | `/markdown/logical-relationship-attribute-pairs/{id}.md` |
| Data Quality Checks | `/markdown/data-quality-checks/index.md` | `/markdown/data-quality-checks/{id}.md` |
| Data Quality Results | `/markdown/data-quality-results/index.md` | `/markdown/data-quality-results/{id}.md` |
| Data Quality Executions | `/markdown/data-quality-executions/index.md` | `/markdown/data-quality-executions/{id}.md` |
| Data Quality Assessments | `/markdown/data-quality-assessments/index.md` | `/markdown/data-quality-assessments/{id}.md` |
| Business Rules (sign-in required) | `/markdown/business-rules/index.md` | `/markdown/business-rules/{id}.md` |
| Data Issues (sign-in required) | `/markdown/data-issues/index.md` | `/markdown/data-issues/{id}.md` |
| Data Use Contracts (sign-in required) | `/markdown/data-use-contracts/index.md` | `/markdown/data-use-contracts/{id}.md` |

`/llms.txt` is a lightweight `text/plain; charset=utf-8` entry point generated
from the category registry. `/markdown/index.md` aggregates live public counts
in SQL and describes the public categories and signed-in destinations. Other documents use
`text/markdown; charset=utf-8`. The existing `/api` mount also aliases these
routes. Internal links resolve relative to their canonical Markdown document paths.

Set the existing `TABLE_OF_CONTEXT_BASE_URL` to the externally reachable application
origin, optionally including a deployment prefix, to publish absolute canonical
URLs. This setting is optional for reading Markdown: when absent, detail
documents use path-only canonical URLs, and caller-controlled Host headers never
supply canonical URLs. An invalid configured value returns 503. The normal
deployment proxy forwards `/` to FastAPI, so `/llms.txt` and `/markdown/` need
no separate proxy rule. Document-relative links also preserve an application
deployment prefix.
Hash-based Vue navigation is independent of this feature.

For local development, setting the URL is optional; without it, entity pages
remain available with path-only canonical URLs. To use absolute canonical URLs,
set the following in `server/.env`, or export it before starting the server
from `server/`:

```bash
export TABLE_OF_CONTEXT_BASE_URL=http://localhost:8000
uv run uvicorn app.main:app --reload
```

Use the externally reachable HTTPS application URL in a deployment, and restart
the server after changing the setting. The URL must contain an HTTP(S) scheme
and host and must not contain credentials, a query string or a fragment. An
optional path prefix is appended to canonical URLs; the reverse proxy must
already route that prefix to the application. This setting does not configure
proxy routing itself. It is shared with the existing MCP URL configuration.

```bash
curl http://localhost:8000/llms.txt
curl http://localhost:8000/markdown/index.md
curl 'http://localhost:8000/markdown/data-products/index.md?page=1&page_size=50'
# Replace 123 with an ID discovered in the index.
curl http://localhost:8000/markdown/data-products/123.md
curl -H 'Accept: text/markdown' http://localhost:8000/api/data-products/123
```

## Public access policy

Public access mode permits anonymous reads of public Markdown categories. Private
access mode requires a browser session throughout. Business Rules, Data Issues
and Data Use Contracts always require a browser session. Signed-in discovery
links to those categories and to related records the caller is allowed to see.
Data Issues reuse the JSON participant and private Glossary checks. Default JSON
requests retain their existing authentication and response schemas.

- Data Domains associated with a public Glossary, published Data Product, Use Case or published Logical Data Model are discoverable. The four fixed Classification definitions are discoverable.
- All Application Domains and Source system identities are discoverable, matching
  the existing public Application Domain explorer. Sources include inactive and
  unassigned records. Source descriptions, environment, URLs, ownership and
  connector settings are omitted.
- Products must be `published`. Use Cases and their Activities are discoverable across all Use Case lifecycle states.
- Glossaries must be explicitly `public`.
- Business Terms must be non-archived and have a published revision in a public
  Glossary. Names and properties come from that revision. A Collection reference can also carry its own local definition.
- CDEs must be `APPROVED`, with an eligible published Business Term in a public
  Glossary. Names and definitions come from the associated Term.
- Assets retired from Table of Context and their quality evidence are excluded. Remaining Assets are discoverable regardless of status or classification. Tags must be active.
- Logical structures require published records and published ancestry. Semantic and physical mapping links use active assertions and eligible endpoints.
- Quality records expose reviewed Check, Result, Execution and Assessment metadata. Asset and Product documents include live scores and coverage without creating assessment snapshots.

Counts, indexes, detail reads, reverse associations, and classification source
links apply the same publication predicates. Missing and inaccessible records
both return 404. Confidentiality labels describe governance metadata; existing
Table of Context classification rules do not themselves grant or revoke catalogue
access. Deployment operators must account for this newly anonymous publication
surface before exposing the application to the internet.

Only reviewed metadata fields are rendered. Ownership includes human display
names, never login names, email addresses, account roles or credentials. Comments,
audit history, raw connector metadata/JSON, source connection settings, and row
versions are excluded. Asset attributes include the existing technical schema
vocabulary (data/native type, nullability, precision, scale, table/view type).
Descriptions are escaped and line-quoted as stored data; stored Markdown cannot
forge headings, HTML, links or navigation. Multiline paragraphs and Unicode remain
readable. This structural escaping does not interpret or execute stored prose.

### Published entity content

The following fields supplement the common stable ID, name, description when
present, `updated_at`, canonical URL and navigation. Relationships are links to
other documents rather than embedded copies of those records.

| Entity | Metadata and connected content |
|---|---|
| Application Domain | Description; parent/child Application Domains and directly associated Source systems. Personal ownership fields are omitted. |
| Source system | Name, source type and active flag; optional Application Domain and associated Data Assets. Operational metadata and connector configuration are omitted. |
| Data Domain | Parent/child Domains; associated public Products, Use Cases, public Glossaries and approved domain-scoped CDEs. |
| Data Product | Definition, status, product type, update frequency and certification flag; Domain, Assets, published Term associations, Use Cases, Tags and classifications. |
| Use Case | Description, status, type, business objective; Activities, benefit descriptions and available measurement/recurrence values; Domain, Products, Terms and Tags. |
| Glossary | Description, public status and Collection marker; Domain, public hierarchy neighbors, eligible Terms and Tags. |
| Business Term | Published revision name, definition and properties, including synonyms when stored as properties; published kind, source concept for imported references, logical mappings; Glossary, published typed Term relationships, Products, Use Cases, CDEs, mapped Assets and Tags. |
| Data Asset | Description, status, qualified name, owner when available, Asset Type and Source system link; reviewed schema attributes, related Products, mapped Terms/CDEs, containment/lineage neighbors, Tags and classifications. |
| Critical Data Element | Published associated Term name/definition; status, criticality, justification, business impact, review date; designation Domain when scoped, Business Term, mapped Assets, Tags and classifications. |
| Tag | Description, slug and color; eligible assigned Terms, Glossaries, Products, Use Cases, Assets and CDEs; classifications supported by the existing Tag model. |
| Classification | Fixed name, description, code and rank; separate direct-assignment and effective-classification listings for eligible Assets, Products, CDEs and Tags. |
| Logical structures | Published Models, Entities, Attributes, reusable Data Types, Relationships and explicit Attribute pairs. Links preserve containment, directional endpoints and active mappings. |
| Data Quality | Checks and assessments link to Assets and Products. Results link to Checks and Executions. Pages show reviewed statuses, scalar outcomes and measurement or assessment dates. |
| Business Rule | Version, status, code, requirement type, severity and expression, with links to published logical subjects and discoverable Data Quality Checks. |
| Data Issue | Reference, title, description, status, category, severity, priority, expected state, business impact, target date and links to eligible subjects. |
| Data Use Contract | Purpose, justification, lifecycle, term dates and deployment state, with links to the Activity and eligible Data Products. |

There is no invented CDE definition, owner team, independent Term-to-Asset
mapping or Tag hierarchy. A missing optional value is omitted rather than
replaced with assumed metadata. A CDE's criticality and its confidentiality
classification remain separate governance concepts.

## Navigation and classifications

Indexes accept `page` (minimum 1) and `page_size` (default 50, maximum 100).
SQL sorts by name and ID and returns total counts, previous and next links.
Empty and out-of-range pages are valid documents. Graph sections show at most
50 links each and provide full continuation indexes at
`/markdown/{category}/{id}/relationships/{key}.md`, with the same paging options.
Relationship types and incoming/outgoing direction are explicit. Live changes
during a multi-page crawl can change its snapshot; repeat the crawl on a stable
catalogue for deterministic completeness checks.

For example, a category page can contain the following navigation (illustrative
records and counts):

```markdown
---
type: "data_product_index"
total: 51
page: 1
page_size: 50
---
# Data Products

- [Customer 360](123.md) — Consolidated customer information

- [Next Page](index.md?page=2&page_size=50)

## Navigation

- [Table of Context Catalog](../index.md)
```

Resolve a relative destination against the URL of the document that contains
it, retaining its query string. Follow the generated continuation link when a
relationship section says **Browse all … relationships**. Relationship keys
identify a listing and direction; they are not entity names. Agents should
discover these links instead of constructing keys from display labels.

Existing Product-Term publication states, Use Case associations, Asset
relationships (including containment and lineage), Glossary membership and
hierarchy, Domain associations, and all six supported Tag target types become
bidirectional links. Domain/Classification tagging is not supported by the
existing model and is not invented here. CDE and Term physical links reuse the
existing published Product-to-Term-to-Asset mapping; there is no independent
physical Term-to-Asset association.

Products, Assets, CDEs and Tags include effective and direct confidentiality levels
and origin links. Lower direct levels remain visible separately from the
highest effective level. Multiple winning sources retain separate origin rows.
Paths involving hidden entities show `Restricted source` without exposing their
identities. Existing graph and explanation limits still apply, including HTTP
413 for oversized graphs and explicit truncated-origin notices.

Published Term properties and Use Case benefits are limited to 100 each with a
truncation notice; the Asset schema attribute codes are allowlisted. These are inline
metadata, not entity relationship lists. Arbitrary custom Asset properties are
not automatically published.

## Representation and HTTP behavior

A representative document (illustrative values):

```markdown
---
type: "data_product"
id: 123
name: "Customer 360"
status: "published"
updated_at: "2026-10-24T10:30:00Z"
canonical_url: "https://catalog.example/markdown/data-products/123.md"
---
# Customer 360

## Description

> Consolidated customer information.

## Data Assets (outgoing)

- [Customer table](../data-assets/456.md) — Linked asset

## Navigation

- [All Data Products](index.md)
- [Table of Context Catalog](../index.md)
```

Explicit `Accept: text/markdown` detail GETs on the existing entity APIs, including
`/assets/{id}` and `/api/assets/{id}`, use the same renderer and access rules as their Markdown documents. An explicitly preferred Markdown media range must have a
positive quality higher than JSON. Ties and wildcard-only requests keep JSON.
Malformed, zero, or out-of-range qualities do not request Markdown. Other
operations and collection APIs retain their existing contracts. `Vary: Accept`
separates detail representations, including default JSON responses.

The negotiated API category paths are `domains`, `data-products`, `use-cases`,
`glossaries`, `business-terms`, `assets`, `critical-data-elements`, `tags`,
`application-domains`, `source-systems`, `logical-data-models`, `business-rules`,
`data-issues` and `data-use-contracts`.
Both unprefixed detail routes and `/api` aliases participate. Note that the
Asset JSON API uses `/assets/{id}`, while its dedicated Markdown URL uses
`/markdown/data-assets/{id}.md`. Classifications have no existing JSON detail
route to negotiate; use their dedicated Markdown documents.

| `Accept` header on an existing detail GET | Selected behavior |
|---|---|
| `text/markdown` | Markdown representation subject to the category access rules. |
| `application/json;q=0.2, text/markdown;q=0.8` | Markdown representation subject to the category access rules. |
| `application/json, text/markdown;q=0.5` | Existing JSON behavior, including authentication. |
| `application/json, text/markdown` | Existing JSON behavior; ties prefer JSON. |
| `*/*`, `text/*`, or no header | Existing JSON behavior; Markdown must be explicit. |
| `text/markdown;q=0` | Existing JSON behavior; a zero quality excludes Markdown. |

The explicit `.md` routes already select Markdown and do not use this negotiation
rule. Collection JSON routes are not negotiated.

Successful documents include `Cache-Control: public, no-cache` and a content-based
ETag. Every request re-reads live metadata before comparing `If-None-Match`,
including weak and multi-value validators. Unchanged documents return 304;
changes to rendered relationship names, Tags or classifications change the ETag.
There is no global invalidation or infrastructure dependency. The overview omits
a volatile generation timestamp to keep conditional responses useful.

Successful body responses also include `X-Content-Type-Options: nosniff`. Capture
the ETag from one response and pass its complete quoted value on the next request:

```bash
curl -i http://localhost:8000/markdown/data-products/123.md
# Replace the placeholder with the exact ETag returned above.
curl -i -H 'If-None-Match: "<returned-etag>"' \
  http://localhost:8000/markdown/data-products/123.md
```

Conditional requests avoid retransmitting an unchanged body; they still execute
the live queries and rendering needed to establish that it is unchanged.

### Errors and troubleshooting

| Result | Meaning and next step |
|---|---|
| 404 | Unknown category, nonexistent/ineligible entity, or unknown relationship listing. Check discovery indexes and publication state rather than trying a different credential. |
| 422 | Invalid ID or pagination input, such as `page=0` or `page_size=101`. Use integer IDs and the documented bounds. |
| 503 on detail publication | `TABLE_OF_CONTEXT_BASE_URL` is absent or invalid. Correct the setting and restart the server. Discovery does not require that origin setting, so it can still work. |
| 413 during classification resolution | The existing classification graph exceeds its supported request limits; the publishing layer does not return a partial, potentially misleading level. |
| 409 during classification resolution | The shared resolver detected an invalid cyclic classification graph. Investigate the underlying associations. |
| 405 on another HTTP method | These publishing routes provide GET operations only. |
| 401 on a JSON detail URL | The request selected the existing JSON representation. Send an explicit, preferred `Accept: text/markdown`, or use the dedicated `.md` route. |

A Product can be readable through an authenticated JSON API but absent from
Markdown because it is not `published`. Likewise, proposed/retired CDEs and
Terms without a published revision are excluded. Missing Asset links on a Term
or CDE can mean there is no eligible published Product-Term mapping; the layer
does not infer a physical link from matching names. A `Restricted source` origin
is deliberate redaction, not a broken relationship link.

These are success-document content types, not a guarantee that every error body
is Markdown. Dedicated route errors normally follow FastAPI's JSON error
handling; negotiated publication errors use a plain-text body with
`Vary: Accept` and `Cache-Control: no-store`.
