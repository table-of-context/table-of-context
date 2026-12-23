# MariaDB source systems

Choose **MariaDB** to discover metadata on a MariaDB 10.6 or newer source. The application catalogue uses PostgreSQL.

## Setup

Use **connection settings → test connection → save → scan**. Supply host, port (default 3306), one database, username and password. Databases and schemas are synonyms; the connector does not create duplicate schema assets. One source-level Data Domain applies through the normal assignment mechanism. Unity Catalog's mapping workflow remains separate.

Passwords are encrypted, omitted from read responses, and retained when edits omit a replacement. TLS defaults to `verify_identity`; provide an approved CA path on the API/worker host when necessary. `required` also checks that the session negotiated an SSL cipher. Plain transport must be chosen explicitly. A container's localhost is not the Docker host; configure the appropriate reachable host/service without exposing a database listener publicly.

Connection, socket read and socket write timeouts are configurable in seconds. These are transport controls, not a total SQL execution deadline. The adapter issues metadata queries and a lightweight connection probe, without retrieving business records or calculating row counts. The source account needs appropriate database visibility/SELECT and SHOW VIEW for collected view definitions. It need not be an administrator. Missing grants produce sanitized permission errors and never authorize missing-object reconciliation after a failed scan.

## Metadata and identity

MariaDB has its own version check and dictionary adaptations:

- Indexes use MariaDB's `IGNORED` field rather than nonexistent MySQL `IS_VISIBLE`/`EXPRESSION` columns. The normalized `is_visible` flag means the index is not ignored by the optimizer; expressions are unavailable.
- Sequence-engine virtual tables, native sequence objects and system databases are excluded. System-versioned business tables are supported.
- Native column types retain unsigned modifiers, widths, precision/scale, ENUM and SET values. `TINYINT(1)` is not automatically classified as a semantic boolean. MariaDB's JSON alias remains the reported LONGTEXT type, with its `json_valid` check retained separately.
- Column order, nullability, default expressions, AUTO_INCREMENT, generated expressions, character sets/collations, primary keys, ordered foreign keys, unique/check constraints and indexes are retained.
- Nonempty table/column comments become source-managed descriptions. Omitted or empty comments do not clear prior descriptions, and stewardship takes precedence. Shared field ownership preserves display names, explicit domains, owners and manual lifecycle intent.
- View definitions are opt-in. Disabling collection stops fetching/refreshing them and retains prior definitions under the existing metadata contract. Definitions and foreign keys do not imply data-flow lineage; native lineage is unsupported.

Identity uses source-scoped, percent-encoded `mariadb://` qualified locators and deterministic hashes, separate from MySQL identities. Repeated unchanged scans reuse Assets and relationships. MariaDB dictionary metadata supplies no durable object UUID: renames cannot be linked reliably, and delete/recreate at an identical locator cannot be distinguished from continuity. Column names have the same limitation. Existing manual Assets are never adopted by name.

Missing detection follows the shared discovered-Asset lifecycle only after successful, uncancelled enumeration of eligible scopes. Existing history and human-maintained metadata remain governed by those rules. Enumeration is not a transactional source snapshot.
