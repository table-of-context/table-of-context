# Business layer Linkage API

Use `GET /business-terms/{term_id}/linkage` to follow how a Business Term
is represented in a Logical Data Model and implemented in physical Data
Assets. The authenticated read starts from the stable Business Term ID.
Use the separate Explorer projection for Product membership and registered
consumption.

## Which relationships appear?

| Starting point | Logical representation | Physical data |
| --- | --- | --- |
| Business Object | Entity | Table or View |
| Business Attribute | Attribute | Column |

Only explicit, active mappings count. A published logical concept remains visible even if no Asset is mapped. If the starting record has no mapping, the graph contains just that record.

Names, data types and shared Domains do not establish a connection. A parent table or Entity provides context. It does not imply a mapping for every child.

## Versioned response

The OpenAPI schema documents `BusinessLinkageResponse` with schema version `1.0`, and includes validated examples for both supported paths:

- `Collateral` (`business_object`) → `Collateral` (`logical_entity`, Mortgage Model) → `mortgage_collateral` (`table`).
- `Accepted collateral value` (`business_attribute`) → `Accepted value` (`logical_attribute`, parent Collateral in Mortgage Model) → `accepted_value` (`column`, parent mortgage_collateral).

In the attribute example, the parent Entity and Table are contextual summaries. They do not become extra graph nodes.

The response contains:

- `schema_version`, `root`, `nodes`, `edges`, `summary`, `completeness` and `limits`.
- Nodes with stable namespaced graph IDs, actual object IDs, typed semantic kinds, three-lane membership, root indication, codes where available, status and definitions capped at 500 characters.
- Lightweight Collection, Logical Model and parent Entity summaries, reusing existing browse references.
- Actual Asset type, qualified name, canonical datatype display, safe Source System summary and explicit parent/namespace context. Existing Asset and Source System summary schemas are reused; arbitrary metadata and connection configuration are excluded.
- Edges with persisted mapping table, ID and mapping type. For example, `represented_by:business_object_logical_entity_mapping:12` identifies assertion 12 independently of node names. Labels are `Represented by` or `Implemented by`.
- Distinct business, logical and physical counts, total nodes and edges, and counts by actual kind. Every edge resolves to nodes in the same response. Ordering uses stable identities rather than mutable names.

No cardinality, Data Product, Use Case, Business Rule, DQ Check, technical Data Flow edge or placeholder is returned.

## Authorization, completeness and limits

The existing `CurrentUser` dependency requires an enabled, authenticated human catalogue reader. The root uses the existing readable-Term/Collection policy; unknown and unreadable roots return the same controlled 404 response (`Business concept not found`). Generic Business Terms return the existing controlled 422 response rather than a fabricated graph.

Logical Models, Entities and Attributes must be published, including an Attribute's containing Entity and Model. Hidden intermediates cannot expose downstream Assets, context or counts. The current authenticated Asset and Source System metadata APIs have no per-record read ACL or lifecycle-state privacy filter. Accordingly, inactive sources and archived Assets remain catalogue-readable; metadata management permissions do not become read restrictions. This API does not invent additional privacy rules or expose connector settings. Anonymous readers cannot access logical/physical context through this endpoint.

Successful responses are complete relative to the authorized direct mappings and supported semantic levels. Optional namespace context is bounded to three containment hops. Empty results and request failures remain distinct.

Limits match the existing Explorer: 200 nodes, 400 edges and 1,000 mapping rows per stage. Context is limited to 1,000 rows per containment hop. Representation, implementation and Asset reads use bulk queries; the service does not load complete logical models or issue one query per concept/Asset. A bound failure returns HTTP 422 with no partial graph:

```json
{
  "detail": {
    "code": "business_linkage_limit_exceeded",
    "message": "Business linkage exceeds the complete-result display limits.",
    "limits": {
      "nodes": 200,
      "edges": 400,
      "mapping_rows": 1000,
      "context_rows_per_hop": 1000
    }
  }
}
```

These errors disclose configured bounds only, without inaccessible IDs, names or totals. Query failures propagate as failures and are never replaced by a successful empty graph.
