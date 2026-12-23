# Data Product Data Explorer

Open a Data Product and choose **Data Explorer**. Select an Asset to see its physical context or follow a registered Use Case to learn who plans to use the Product.

For integrations, request `GET /data-products/{product_id}/explorer`.

The selected catalogue entry remains the only Product in the graph. A managed Product uses its immutable current publication's declared Asset IDs; an unpublished entry uses explicit persisted membership. Directly included Assets remain visible without Logical mappings. Explicit published Entity/Table and Attribute/Column implementation mappings supply reverse semantic context; active Business representation mappings are filtered through existing Collection visibility SQL. Neither matching names nor shared Source Systems establish a link. Other implementations of the same logical concept and other Products sharing an Asset are not expanded.

A table-only association can show mapped Columns through explicit containment, labelled **Column of**, followed by **Included in** from the Table. That path does not establish individual Column exposure. Published column projection is authoritative and excludes other Columns from that path. Registered Use Cases belong to the exact Product ID and do not prove actual access.

Root-only and partial graphs remain useful. Existing 200-node, 400-edge and 1,000-row limits apply without silent truncation. Queries are bulk and bounded; inspector selection, pan and zoom do not reload the graph. Node highlighting and **How it connects** follow the evidence direction for both upstream and downstream selections. Product inspectors list included Assets and precise membership evidence. Product navigation uses the working `#products/{id}` route.

If a lane is empty, check whether a visible mapping or registered association exists. A shared name or Data Domain alone cannot establish one.
