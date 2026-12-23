# Business layer Data Explorer

Open a Business Object or Business Attribute and select **Data Explorer**. Start with the local view to follow mappings in context. Switch to the cross-domain view to see where other teams have adopted the same meaning.

## API and visibility

Use `GET /business-terms/{id}/explorer?view=local` for the default view or set `view=cross_domain`. The response counts distinct visible records. An unsupported view or a graph above 1,000 query rows, 200 nodes or 400 connections returns 422.

The root uses the existing readable-Term/Collection policy. Logical concepts and their containing Entity and Model must be published; mapping assertions must be active. An unpublished intermediate never yields a shortcut or downstream count. Signed-in human catalogue readers retain existing Asset, Data Product and Use Case visibility, including all Use Case lifecycle states. Logical Model browsing already requires authentication, so anonymous visitors receive a sign-in message in the tab. Only safe Source System identity, datatype and physical context enter the graph; connector settings and arbitrary Asset metadata are not serialized.

## Membership evidence

- Business Object → Logical Entity and Business Attribute → Logical Attribute use their canonical mapping tables, labelled **Represented by**.
- Logical concept → Asset uses its explicit active implementation mapping, labelled **Implemented by**.
- `data_product_asset` refers to an exact Data Product entry, preserving its major-version identity. The display uses that entry's published or proposed version; it never resolves to the latest entry in its family.
- A published release's `schema_snapshot.elements` is authoritative. A registered Asset omitted from that snapshot cannot establish inclusion. Declared columns are resolved by stable Asset ID, with snapshot-local parent names used to identify their table scope.
- Explicit column membership or an authoritative declaration identifying the column yields a direct **Included in** edge. If only a parent Table/View is registered, the graph retains the evidenced **Column of** step within the physical lane, then **Included in** from that parent. The inspector explicitly says this does not establish individual column exposure. An existing declared column projection cannot be expanded to an unlisted column.
- **Registered consumption** links an exact reachable Data Product entry to a Use Case through `data_product_use_case`. One Use Case shared by several Product versions appears once, preserving every incoming edge and root path. The inspector shows its description, business objective, owner and Domain, with a separate **Open use case** action. Registration does not establish actual data access.
- Names, domains, Source Systems and Use Cases do not establish Asset membership. Missing mappings and unlinked Assets retain their partial paths. Shared Product entries have one card and all evidenced incoming paths.

No persistence gap was found and no migration was introduced.

## Authoritative meaning and local adoption

The **View** selector separates two questions:

- **Local lineage** shows the authoritative concept, the selected reference when imported, and mappings belonging only to that selected local ID. Opening an authoritative concept follows its own mappings.
- **Cross-domain lineage** resolves the authoritative concept and reads its authorized direct references in one batch, following mappings from every distinct local ID. Opening an imported concept subtly emphasizes its original branch.

An **Imported into** edge runs from authority to local reference only when `referenced_business_concept_id` records that pointer. Equal names, Collections and Domains never create adoption or implementation edges. Both identities remain in the graph; a reference's mapping is never reassigned to its authority. Archived concepts remain traceable and explicitly marked. Collection visibility applies to both local and authoritative records before nodes, counts or reuse metadata are returned.

Business nodes include their local Collection and Domain, import pointer, authoritative origin and authorized adoption Collections. The response adds `lineage_view`, `selected_business_id` and explicit reachability-based `branch_ids`. The shared imported-origin hover card provides original-item governance and navigation. The authoritative badge provides governance and authorized reuse context.

**Show layers** hides presentation bands and their nodes/incident edges; it never creates shortcut edges across hidden layers. Consumption combines Products and Use Cases. Counts are recomputed from distinct visible nodes, with logical and physical kinds retained. Branch focus filters recorded reachability and has an explicit return action; ordinary card selection does not change the view, layout or zoom. Coverage describes the three mapping layers only, not completeness, compliance or actual access. Missing logical or physical mappings are labelled explicitly.

## Workspace behavior

The four bands separate business meaning, logical definitions, physical data and consumption. A dashed green line marks adoption. Solid lines show mappings, containment and consumption. An empty band means there is no visible connection at that level.

Select a card by mouse or keyboard to open its details. Focus a branch to follow one path through a large graph. Use the minimap to move around and **Fit to view** to see the whole graph again. Press Escape to dismiss details shown on hover or focus.

Continue from an [Asset](asset-data-explorer.md), [logical model](logical-data-explorer.md), [Data Product](product-data-explorer.md) or [Use Case](use-case-data-explorer.md).
