# Demo catalogue

Use the full demo to explore Catalogue discovery, publication, quality history,
Data Issues and approvals. The data is synthetic. Use a disposable local
development database such as `catalog_demo`, separate from your usual
catalogue and the databases used for integration tests.

## Start with Docker PostgreSQL

After `npm run setup`, run `npm run demo` from the repository root.
It starts the separate `toc-demo` Compose project on 127.0.0.1:55434,
migrates `catalog_demo` and runs the full seed. It ignores `server/.env`.
If the database port is occupied, set `TOC_DEMO_DB_PORT` in your shell
before first use and keep that value for future runs.

Save the initial administrator password as described below. Follow the
22 numbered stages in the terminal. The first run allows up to 30 minutes
for discovery alone. The full seed took about 51 minutes during validation
on Ubuntu under WSL 2. Subsequent starts skip a completed seed.

Open [the demo](http://127.0.0.1:18080) when the servers are ready.
The API uses port 18000. Keep the terminal open and use Ctrl+C to stop
the servers. Stop PostgreSQL with `docker compose -p toc-demo stop db`.
The next run reuses the saved data.

## Load and verify the demo

1. Create a database owned by the local Table of Context role. Set its name in
   `server/.env`, check any shell overrides and apply the migrations.
   [Local database setup](installation.md#postgresql) · [Migrations](installation.md#database-migrations-and-demo-data)
2. Run the seed interactively from `server/`.

   ```bash
   uv run --no-sync python -m scripts.seed_demo --confirm
   ```

3. Save the initial `john.doe` administrator password when it is printed. The
   seed displays it once, after account creation. Keep the output containing
   the password out of persistent logs. Reruns preserve the existing password.
4. Wait for `Complete demo seed finished successfully.` before signing in.
   Look for Data Domains, Business Glossaries, Use Cases and Data Products.
   A successful migration or scan alone does not establish demo completion.

The runner uses the effective application database settings and refuses
production mode. It needs a valid and stable encryption key, a PostgreSQL role
with a nonblank password, and local discovery access to the configured
database. No API process or separate scan worker is needed for this command.
The Unity examples are synthetic. A live external Unity server is optional for
connector experiments. [Local Unity environment](unity-catalog.md#install-unity-catalog-locally-with-its-ui)

## Phase reference

The demo loads in 22 phases. Use the phase number to identify where a load stopped.

| Phase | What to look for |
| --- | --- |
| 1 | Bootstrap account, configured PostgreSQL discovery, base catalogue, Tags, CDEs and business discussions. Defers ODCS contracts. |
| 2 | Synthetic metadata and Asset Tags in the Customer Data Domain. |
| 3 | Sample Unity lineage. |
| 4 | [Application Domains and the shared Unity Catalog Source System](demo-application-domain-seeds.md). |
| 5 | Unity Catalog Asset inventory and delegated exclusions. |
| 6 | [Domain Products and their outputs](demo-domain-data-product-seeds.md). |
| 7 | [Relationships between Products and Terms](demo-domain-data-product-term-seeds.md). |
| 8 | [Domain monitoring and quality evidence](demo-domain-data-quality-seeds.md). |
| 9 | Denser history for the same Domain Assets. |
| 10 | Quality evidence for Unity and the configured PostgreSQL Source System. |
| 11 | [Technical Asset discussions](demo-comment-seeds.md). |
| 12 | [Confidentiality examples](demo-classification-seeds.md) for the completed catalogue. |
| 13 | Checks the [Data Issue scenario](demo-data-issue-seeds.md) prerequisites. |
| 14 | Writes the synthetic Issues. |
| 15 | [ODCS contracts and approval history](demo-data-use-contract-odcs-seeds.md). |
| 16 | [Synthetic events](audit-explorer.md#demo-catalogue-events) linked to catalogue records. |
| 17 | [Business Objects, Attributes and Collections](demo-business-layer-seeds.md). |
| 18 | [Logical model portfolio and mappings](demo-logical-data-model-seeds.md). |
| 19 | [Business Rule examples](business-rules.md). |
| 20 | [Synthetic AMLR demonstration](demo-amlr-seeds.md). |
| 21 | Demo login dates and account states. |
| 22 | Checks [Business, Logical and physical coverage](demo-vertical-linkage-seeds.md). |

Phase 15 adds the base set of Data Use Contracts plus one Approved, one
Proposed and one Rejected contract per country in the demo portfolio. The runner stops on the first failure.
Previously completed phases retain their data.

## Recover or rerun

- Check the effective database and stable encryption key first. If you have
  already registered this database under another Source System code, supply
  `--source-system-code CODE`. The code identifies the configured source.
- For a failed discovery, inspect scan history and resolve the connection or
  permissions problem. Let an active scan finish before retrying. The reference
  seed can use its own worker, or wait for an existing worker that claims the
  job first.
- Resolve the first failed phase and rerun the same command. Existing accounts
  and immutable publication evidence are preserved. Scan and quality execution
  history may advance.

Explore [Asset descriptions](demo-asset-descriptions.md), [Tag assignments](demo-tag-seeds.md), [Critical Data Elements](demo-cde-seeds.md) and [publication history](demo-data-product-publication-seeds.md).
