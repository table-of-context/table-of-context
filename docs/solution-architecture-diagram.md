# How information moves through Table of Context

[Open the architecture diagram](solution-architecture.svg) to trace a request from a browser, external application or assistant.

1. The caller signs in or presents its own credentials. Its permissions determine what it can read or change.
2. Catalogue operations use PostgreSQL to record definitions, ownership, relationships and decisions. The source platform retains the underlying business data.
3. Background workers handle longer tasks such as metadata scans. Follow scan history to see which work completed and where a connection needs attention.
4. Optional search and AI services help people discover and interpret records. Access requests still follow the [approval workflow](governed-data-use.md).

See the [architecture overview](solution-architecture.md) for deployment boundaries and [source systems](source-systems.md) for connection requirements.
