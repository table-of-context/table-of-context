# Contributing to Table of Context

Start with a [local installation](installation.md) and a disposable PostgreSQL database. Pick one workflow and use the [architecture overview](solution-architecture.md) to understand which people, permissions and data it involves.

## Root commands

Run `npm run check` for lint, formatting, design and type checks. Run `npm run build`
for the production client build. These checks are separate from the test commands.

The root server and browser runners use the `toc-test` Docker Compose project on a
Docker-assigned loopback port. They ignore `server/.env`. After all runs finish, stop
the test service with `docker compose -p toc-test -f compose.yaml -f scripts/local-db.yaml stop db`.
The `npm run db:stop` command controls the development service.

## Choosing a test run

From the repository root, use Node 24, the locked client and server installs, Docker Compose and uv.
The browser commands also need the Playwright Chromium version from the client lockfile.
Use `(cd client && node_modules/.bin/playwright install chromium)` to install it if needed.
`npm run test:full` also uses `python3` for the repository tooling tests.

| Command | Scope |
| --- | --- |
| `npm run test:fast` | Small client permission and server contract generation smoke tests |
| `npm run test:changed` | Working tree, index and untracked files. Set `TOC_BASE=main` to include changes since branching from local main |
| `npm run check` | Lint, formatting, design compliance and type checks |
| `npm run test:unit` | All Vitest files and the lighter pytest group |
| `npm run test:backend -- tests/assets/test_asset_hierarchy.py -q` | Send a path relative to `server/` and flags directly to pytest |
| `npm run test:integration` | The complementary database, API, migration and script group |
| `npm run test:seeds` | Seed scripts, including real bootstrap and repeat runs |
| `npm run test:slow` | All script and migration tests plus backend browser modules |
| `npm run test:e2e` | Entire Playwright collection with an isolated API, database and Vite process |
| `npm run test:visual` | Curated Playwright visual workflows |
| `npm test` | All Vitest and pytest cases |
| `npm run test:full` | Root Python tests, Vitest, pytest and Playwright |

### Check a change locally

Preview the selection before starting a potentially long run. The default comparison
includes staged, unstaged and untracked files. To include committed branch changes,
set `TOC_BASE` to a locally available branch or commit on both commands.

```bash
TOC_BASE=main npm run test:changed -- --list
TOC_BASE=main npm run test:changed
```

An unavailable base fails. The preview prints commands without executing them.
Direct test edits select those files. Mapped server changes select the corresponding
test folder. Client source changes select Vitest and the feature’s browser tests,
or the whole browser suite for shared components. Deleted code, shared backend
infrastructure and unmapped changes can select `test:full`. With no code changes,
the command runs `test:fast`. Check affected callers yourself, especially for API,
authorization and shared component changes.

For a specific failure, run just the relevant command from the root.

```bash
npm --prefix client test -- src/services/applicationPermissionSelection.test.ts
npm run test:backend -- tests/assets/test_asset_hierarchy.py -q
npm run test:e2e -- e2e/source_system/source-scan-progress.spec.mjs
```

Inside `client/`, `npm test` runs only Vitest and `npm run test:e2e` expects a
running application. See [browser setup](../client/e2e/README.md) and
[server test selection](../server/tests/README.md) for the direct runners.

The two pytest groups cover the server inventory once between them. The split uses
fixture names and paths, so even `test:unit` needs PostgreSQL. Seed, slow and visual
commands overlap the broader suites. `test:full` runs the default collection with its
existing skips. It does not enable external providers, pre-seeded demo checks or
[release concurrency checks](../.github/development.md#pull-request-and-release-ci).

### Measuring a change

Run `TOC_WORKERS=1 npm test` and `TOC_WORKERS=2 npm test` on comparable hardware.
For a smaller comparison, run the same list of modules twice with
`TOC_WORKERS=2 bash scripts/local.sh test --plan changed tests/assets tests/authorization`
and change the worker count. Allow at least one independently runnable module per worker.
Small selections often finish faster with one worker. The planner defaults to two
workers for full and grouped runs, and one for smoke and changed-file runs.
`TOC_WORKERS` accepts 1 through 16. Direct `test:backend` runs bypass this setting. Set `TOC_BROWSER_WORKERS` separately for Chromium (default two).
Avoid simultaneous runs against the same test service.

The first worker retains `catalog_test` for exact-name checks. Additional workers clone a
newly migrated, per-run PostgreSQL template on the test-only Compose service. Each runs
pytest sequentially and owns its schemas. The runner removes its clones and template on
exit. Module fixtures may commit immutable reference rows once, then bind each test to a
separate outer transaction with savepoints. Exercise real commits, reruns, migrations
and concurrency on their own fixtures. Never clone a developer database.

For planned server runs, open the directory printed at startup under
`test-results/performance/<suite>/<run>/`. Each worker writes a JSON report.
Parallel runs also save worker logs. A single worker prints directly to the terminal.
If a run fails, check those logs and rerun the failing node with `npm run test:backend --`
followed by its pytest node ID. Direct pytest runs bypass the planner.

On success, `summary.md` shows timings. Unfiltered successful full server runs
refresh `test-results/performance/history.json`. The planner uses estimates for
new tests and keeps most files together to reuse their fixtures. The report
shows setup, call and teardown times, worker balance, slow modules and regressions of
at least five seconds and twice the previous duration. Browser JSON includes individual
durations, skips and retries. The CI summary and timing artifacts provide the same data.
Local lint and type caches live under `test-results/performance/client/`. Run
`npm --prefix client run lint -- --no-cache` to bypass ESLint caching.

### What CI checks before merge

Pull requests run the complete default suites. Changed server modules run earlier
within their assigned partitions. Eight PostgreSQL jobs use the same timing
snapshot, and four browser jobs split the Playwright collection. CI checks the
combined inventories and reports skips separately. The client also runs the
accessibility gate with axe. Main pushes, nightly runs and manual dispatch use
the same application checks. Manual dispatch adds dedicated concurrency tests.
See [how to read CI results](../.github/development.md#read-the-ci-results).

### Adding coverage

Start with the narrowest test that observes the behavior. Use real PostgreSQL for SQL,
transaction and constraint behavior. Use browser tests for user workflows, accessibility
and layout. Explain in the pull request why a fresh migration, full demo seed or expanded
viewport and theme matrix is needed, and include timings. Preserve assertions, query
budgets and existing cases when optimizing shared setup.

## Organize application code

Keep HTTP handling, request schemas, business rules and persistence together
in each domain. Follow the domain's existing structure. Extract a subpackage
for a distinct workflow when its files become hard to navigate. Keep Vue
screens with their feature components and share reactive logic through
composables. Generate API types from FastAPI's OpenAPI schema.

## Trace a protected page

Open **My Tasks** as a reviewer with a pending request. Check which decisions are available. Compare the same page with a different account. Each person should see only the work assigned to them.

The [contributor walkthrough](../.github/development.md#trace-a-protected-page) follows that example from sign-in through the authorization decision.

## Check a change

Follow the [contribution guide](../CONTRIBUTING.md) and the [development checks](../.github/development.md). Use isolated data for checks that change accounts, records or database structure. Keep private details out of reports.
