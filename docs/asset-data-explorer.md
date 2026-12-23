# Asset Data Explorer

Open a Data Asset and select **Data Explorer**. Choose a node to inspect its relationships. Switch to **Lineage** to follow technical dependencies.

`GET /assets/{asset_id}/explorer` returns the authenticated `ExplorerGraph`, with `root_kind: asset` and the actual physical type on the root node. In public access mode, `GET /public/assets/{identity}/explorer` returns the public-safe graph. Both use the shared membership and registered Use Case traversal. Selecting a node does not fetch the graph again. All inspector context is in the authorized graph snapshot.

Only explicit mappings involving the exact selected Asset supply semantic context. Sibling implementations and a Table's Columns do not expand automatically. Column membership is direct when explicitly declared; table-only membership uses a **Column of** edge followed by **Included in**, with evidence explaining that individual Column exposure is unspecified. Authoritative publication column scope and exclusions remain enforced. Exact Product entries retain their own versions, and their registered Use Case links do not prove actual access. Root-only paths remain useful; limits fail explicitly rather than silently truncate.

For example, a column can belong to a table included in a Product even when no Business Term is mapped to that column. Check the relationship labels before assuming the Product exposes the column.
