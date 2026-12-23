# Use Case Data Explorer

Open a Use Case and select **Data Explorer** after **Data products**. Follow a Product to its published Assets and mapped concepts. Select a Product to see the registered version and available evidence.

For integrations, request `GET /use-cases/{use_case_id}/explorer`.

Registration is metadata evidence and does not prove actual access. This graph uses registered associations, distinct from the existing contract-based Data products section. Root-only, partial and restricted graphs remain useful; configured node/edge/row limits fail clearly rather than silently truncate. No schema migration or new development records were required.

A Use Case can have Business Terms of its own. Those terms do not automatically become mappings to every Asset used by the Product. See [Data Products](product-data-explorer.md) to trace a single Product.
