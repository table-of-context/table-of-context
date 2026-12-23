# MongoDB source systems

MongoDB uses the normal source connection, encrypted credentials, scan queue, worker leases, policy snapshots, asset persistence and audit paths. Table of Context stores its own catalogue in PostgreSQL. The adapter uses the official PyMongo driver and runs synchronous operations outside asynchronous HTTP handlers.

## Asset model

Asset types are configurable records with seeded keys and containment constraints. Collection (`collection`) and Field (`field`) extend these records rather than changing existing type IDs. Reusing Column would incorrectly imply relational nullability and SQL operations; introducing a separate document asset for every record would expose data and create unbounded inventory.

The hierarchy is Database → Collection or View → Fields, without an artificial Schema. Every Field has a direct `contains` relationship from its dataset, including nested fields. A separate `field_parent` relationship supports nested navigation and classification inheritance. Dataset membership therefore remains directly queryable. Classifications inherit from databases, datasets and parent fields; recursive propagation uses distinct traversal to tolerate cycles.

Canonical paths contain string segments and a null array-element marker. `['address', 'city']`, `['address.city']` and `['items', null, 'name']` remain distinct. The display path is descriptive; identity uses the structured path. No assets represent document records or array positions.

Collection identity uses the source-scoped collection UUID where available. A same-UUID rename preserves identity; recreation with a different UUID creates a distinct asset. Views without a provider UUID use their database-qualified locator, so a rename cannot reliably preserve identity. Fields use their owning dataset identity and canonical path, independent of observed types or sampling order. Field renames without provider IDs cannot be recognized as identity-preserving changes.

## Configuration

Select MongoDB, assign one Data Domain, configure the connection, test it, save and scan. MongoDB does not use Unity Catalog's multi-domain rule wizard. Connection testing authenticates, pings and enumerates metadata in the selected database; ping alone is insufficient.

The default port is 27017. Authentication database, replica-set name, seed hosts, SRV addressing, TLS/CA verification and bounded selection/connect/socket/query/scan timeouts are supported. Credentials are passed separately to PyMongo and stored using existing encryption; editing without a password retains the stored secret. TLS defaults on; explicitly disable it only for an appropriate local deployment. The configured database must not be an internal admin/config/local database. An optional exact collection-name list narrows discovery. Use environment variables for test credentials, never tracked defaults or connection URIs containing secrets.

With `SOURCE_EGRESS_ALLOWLIST` enabled, enter one approved host and port and
leave SRV discovery off. The connector uses a direct connection, including when
a replica-set name is configured. Select a member or router that serves the
metadata reads. The connector stays on that endpoint if the topology changes.

## Declared and observed evidence

Metadata-only mode is the default. It reads collection/view inventory, options, validators and indexes, without reading documents or executing view pipelines. Compound index order and uniqueness are metadata, not inferred primary/foreign keys. View source and pipeline are declared metadata, not fabricated native lineage.

Supported `$jsonSchema` declarations produce fields, descriptions, BSON types, required flags and bounded constraints. Validators may be partial, permissive or warn-only; metadata never claims that these prove complete structure. Unsupported expressions retain bounded metadata and parsing limitations.

Sampling is explicitly enabled and reads a bounded natural-order prefix, not a random or exhaustive sample. Defaults per collection are 100 documents, depth 8, 20 inspected array elements, 500 fields and 4 MiB processed data. Configuration constrains each limit; query and total scan deadlines also apply. Views are never sampled. Sampled records are processed transiently: only structure and aggregate observations persist. Raw documents, example values and source exception text are not stored or logged.

Declared and observed evidence remain separate. BSON types retain ObjectId, string, bool, int32/int64, double, Decimal128, date, binary, object, array, null and mixed types. Missing differs from null. Top-level presence uses sampled documents; nested object presence uses parent occurrences; array-element presence uses inspected elements. The UI labels the basis, sample size, null count, observation time and truncation. These measurements are not whole-collection completeness or quality scores. Disagreement between declarations and observations is retained.

Field evidence is conservative and last-known: omission does not clear an earlier declaration or observation. Fields absent from later samples remain stored. Sampling cannot prove field removal. Complete collection enumeration can reconcile missing datasets; failed, cancelled or changing inventories cannot certify destructive reconciliation. Steward descriptions, display names, explicit domain overrides and lifecycle intent retain the existing ownership safeguards.

## Shared feature integration

| Area | Behavior |
|---|---|
| Asset/source browsing | Collection/View and Field icons, filters, separate counters, nested evidence browsing |
| Products | Collections are selectable datasets; Fields behave like Columns and are not directly selectable |
| Publication | Collection/Field mappings are valid kinds; document structure compatibility remains unproven rather than treating a sample as an exhaustive schema |
| Business Terms/CDEs and logical mappings | Collections and Fields participate through existing dataset/attribute links |
| Classifications | Dataset and parent-field inheritance, including nested arrays |
| Tags, issues, ownership and permissions | Existing generic asset mechanisms and authorization apply |
| Data Quality | Generic governance/evidence remains available; SQL execution and MongoDB document-query execution are not implemented |
| Explorer, APIs and MCP | Existing asset records and access paths; paginated authorized document-field API and metadata evidence |
| Lineage | Manual relationships remain available; native MongoDB lineage and inferred ID-field foreign keys are unsupported |

The adapter advertises its capabilities. Selecting a Collection does not imply that relational SQL checks, SQL parsing or native lineage collection are available. Pipeline metadata does not establish arbitrary column-level lineage.
