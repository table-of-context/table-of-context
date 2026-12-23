# Server tests

Tests mirror their owning `app/` package where possible, including subpackages
such as `connectors/unity_catalog/` and `semantic_index/retrieval/`.
Cross-domain tests live with the capability they exercise. Application-wide
startup, API contract, and health tests remain at the root. Tests for `scripts/`
and Alembic migrations live in `scripts/` and `migrations/` respectively.

Shared fixtures, test helpers, and fixture data remain at the root so domain
folders inherit the same isolation and fixture behavior. Legacy `_mysql` names
remain unchanged; application database tests require isolated PostgreSQL.

## Run from the repository root

The root scripts start the `toc-test` Compose service and ignore `server/.env`.
Use paths relative to `server/`, including the `tests/` prefix.

```bash
npm run test:backend -- tests/assets/test_asset_hierarchy.py -q
npm run test:backend -- tests/core/database/test_postgresql_errors.py::test_unique_and_invariant_failures_are_not_transaction_retries
npm run test:backend -- tests/source_systems tests/connectors/unity_catalog --durations=20
```

`test:backend` forwards arguments to a single pytest process. For the entire server
inventory with the planner, run `bash scripts/local.sh test --plan full`.
Root `npm test` also runs Vitest. The [command guide](../../docs/development.md#choosing-a-test-run)
explains the unit, integration, seed and slow selections.

## Isolate PostgreSQL work

Within a planned run, worker zero uses `catalog_test`. Extra workers get their own
clones of a newly migrated template. Tests run sequentially within each database.
Avoid overlapping local runs against the same service. Use
`TOC_WORKERS=1 bash scripts/local.sh test --plan full` to check for order dependence.

Use `mysql_catalogue` for a module-owned PostgreSQL schema. Script tests that consume
the reference seed can request `reference_catalogue` from [scripts/conftest.py](scripts/conftest.py).
It seeds once per module. Each consumer must roll back its own changes. See
[the product fixture](scripts/test_data_product_seed_mysql.py) for the outer
transaction and session savepoints. Keep independent fixtures for tests of the
seed itself, real commit visibility, migration reversal and concurrent sessions.

For direct `uv run pytest` from `server/`, configure a dedicated PostgreSQL 16+
database ending in `_test` first. The direct command uses your environment and
does not provision worker databases. External services and seeded catalogues
retain their documented opt-ins. Never use a development or production database.

## Investigate a failure

Check the run directory printed at startup. Parallel runs save `worker-*.log` and
`worker-*.json`. Copy the failing node ID into `npm run test:backend --` and add
`-vv --tb=short`. For a setup failure, reproduce the module as well as the single
case. On success, compare setup, call and teardown times in `summary.md`.
See [CI partition checks](../../.github/development.md#pull-request-and-release-ci).

Archived validation reports retain the flat test paths used for their runs.
