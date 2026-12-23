# Logical Data Model Data Explorer

Open a published Logical Data Model and choose an Entity or Attribute in **Data Explorer**. Follow explicit mappings back to the Business layer or forward to tables, views and columns. Select a Product to see how it is used.

A path can stop at an unpublished or inaccessible record. A registered Use Case describes intended consumption and does not prove access. If the view exceeds 200 nodes, 400 connections or 1,000 rows, choose a narrower starting point.

## Logical Model AI Mapper

Logical Data Model workspaces offer **AI Mapper** immediately after **Data Explorer**
at `#logical-data-models/{model_id}/ai-mapper`. Select a Database or Table and explicitly
press **Analyze** to enqueue a metadata-only comparison; opening the tab never calls
the provider. The existing model governance rules authorize analysis and review,
independently of Asset custody or private Business concept visibility.

The versioned prompt includes model description, Data Domain ancestry, Application
Domain context, published Entity and Attribute definitions, parent Entities, Source
System context and explicit physical containment paths. Arbitrary Asset metadata,
sample values and connection credentials are excluded. Both axes are batched within
the configured UTF-8 context budget without truncating definitions. Separate batches
and strict structured IDs enforce **Entity → Table** and **Attribute → Column**;
Databases, Schemas and Views are context rather than mapping endpoints.

Each proposal retains an independent Accept/Decline decision. Approval rechecks live
model governance, publication, semantic level, containment and existing implementations
under canonical locks, then records the implementation and decision atomically.
It never replaces an existing implementation or rewrites Business links, including
private or ambiguous Business associations. Imported logical properties are preserved.
Clearing analysis removes only its proposals and decisions, not accepted mappings or
audit history. Saved run IDs restore through `?analysis={id}`. Failed and incomplete
runs are explicit rather than empty success.

The OpenAPI contracts live under
`/logical-data-models/{model_id}/ai-mapping-analyses`: `GET /access`,
`GET /available-assets`, `POST` to enqueue, `GET /{analysis_id}`,
`POST /{analysis_id}/suggestions/{suggestion_id}/accept` or `/decline`, and
`DELETE /{analysis_id}`. Clear referencing analyses before deleting their catalogue records.

All three mapper queues share the `python -m scripts.ai_mapping_worker` process
and advisory lock, scheduled by creation time. API startup supervises this worker
automatically. Set `AI_MAPPING_WORKER_AUTOSTART=false` only when supervising the
worker externally; see the [AI mapper reference](../server/app/glossaries/ai_mapping/README.md).
Review history is audited under the requesting
user; accepted canonical assertions also receive the model-governance audit receipt.
