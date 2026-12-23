# Solution architecture

## Overview

Table of Context connects business meaning, technical metadata and governed data use. PostgreSQL 16 or later holds the catalogue. Source platforms retain the business data.

[Explore the architecture diagram](solution-architecture-diagram.md).

## Client

The web interface lets you discover data, review definitions and make decisions. Each signed-in request uses your catalogue session. What you can see or change depends on your responsibilities and the record you open.

## Server and persistence

The service checks each request against current permissions. For example, publishing a Data Product checks the selected Assets and their schema before saving the release. A failed check leaves the previous release intact.

Background workers scan sources using the scope recorded when the scan was requested. Scan history distinguishes the metadata observed from the parts of a source that were outside that scope.

## APIs and MCP

- **REST APIs** support catalogue browsing, governance workflows, administration and external-application integrations, including metadata scanning and Data Product publication. Interactive API documentation is available at `/docs` in development. The reference production proxy blocks interactive documentation and raw OpenAPI routes. [Reference deployment](docker-deployment.md)
- **Model Context Protocol (MCP)** exposes structured tools through **FastMCP**, using Streamable HTTP at `/mcp` by default. Compatible external assistants can search, inspect relationships and perform explicitly authorized actions, including governed access requests.
- **Built-in chat is separate from MCP:** it uses a configured generation provider and the signed-in person’s permissions. Both interfaces enforce catalog permissions through shared services.

## Domain models and relationships

These are persisted catalogue models, distinct from the AI models described below.

| Model group                              | Main relationships                                                                                                                                                                                                                                                                |
| ---------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Data Domains and Application Domains** | Separate governance accountability from application context. Data Domains form a hierarchy and carry user responsibilities. Source systems link technical metadata to its application context.                                                                                    |
| **Glossaries and Business Terms**        | A glossary contains many terms. Terms can represent Business Objects or Business Attributes, have typed relationships and retain separate working/published revisions. Critical Data Elements designate governed terms.                                                           |
| **Logical Data Models**                  | A model links to a Data Domain, Application Domain, or both. It contains Entities, Attributes, data types and relationships. Business Objects map to Entities; Business Attributes map to Attributes. Explicit mappings connect these to physical Assets.                         |
| **Source systems and Assets**            | A Source system supplies typed Assets such as databases, schemas, tables and columns. Explicit Asset relationships describe containment and lineage.                                                                                                                              |
| **Data Products**                        | A Product explicitly groups Assets and links to Business Terms and Use Cases. A Product Family groups environment/major-version entries; each entry retains immutable published Releases. Containment alone does not imply Product membership.                                    |
| **Use Cases and Data Use Contracts**     | A Use Case records purpose and Business Values. Each Contract belongs to one Use Case and covers multiple Products through per-product approval records. Immutable revisions distinguish current, approved and implemented terms. A discovery link is not permission to use data. |
| **Rules, quality and issues**            | Domain-owned Business Rules apply to logical Entities/Attributes and link to Data Quality Checks. Each Check targets one Asset and retains execution results. Data Issues link affected catalogue subjects to remediation actions, evidence and revision history.                 |

Users provide ownership, stewardship and approval accountability. Tags, classifications, comments and audit records add shared context across catalogue subjects.

## AI, security and engineering

Generation uses a separately configured provider. Semantic retrieval combines keyword matching with local **Qwen3-Embedding-0.6B** or hosted **Azure OpenAI** embeddings and **Qdrant** vectors. Vectors are derived indexes, not authoritative records; results are reloaded and authorized against PostgreSQL. AI mapping proposes links for review rather than silently changing the catalogue.

Local sign-in or a connection to Microsoft Entra ID or Google establishes a Table of Context session. Server-side roles, domain responsibilities and resource-specific rules govern access, and external agents and applications use separately scoped credentials. Anonymous discovery exposes only approved projections. [Supported OIDC providers](oidc-authentication.md#supported-providers)

Source-system access is provisioned separately from contract approval.

See [MCP](mcp.md), [AI discovery](agentic-chat.md) and [semantic indexing](semantic-indexing.md) for integration options.
