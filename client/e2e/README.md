# Browser regression checks

Specs mirror their owning folder under `src/components/` where possible.
Cross-component checks live with the main workflow or in `shared/`; reusable
fixtures stay in `fixtures/`. Keep snapshot directories beside their specs.

## Run with an isolated application

From the **repository root**, use the locked client and server installs and start
Docker. Install Chromium once with `(cd client && node_modules/.bin/playwright install chromium)`.
Choose one of these runs.

```bash
npm run test:e2e -- e2e/source_system/source-scan-progress.spec.mjs
npm run test:e2e -- e2e/data_product
npm run test:visual
npm run test:e2e
```

The root runner starts Vite and the API on loopback ports, migrates a temporary
PostgreSQL database and cleans up those resources on exit. It disables snapshot
updates. To reproduce a failure with a single browser worker, prefix the command
with `TOC_BROWSER_WORKERS=1`. Look under the printed
`test-results/performance/browser/<run>/` directory for `results.json`, server
logs and any evidence saved by the specs. See [Choosing a test run](../../docs/development.md#choosing-a-test-run)
for the combined suites.

## Run against existing test servers

From **`client/`**, `npm run test:e2e` invokes Playwright directly. Start Vite
with its proxy pointed at an isolated test API first. Set the same API target
for direct Swagger checks. Adjust both example URLs to match the running servers.

```bash
E2E_BASE_URL=http://127.0.0.1:8095 \
TABLE_OF_CONTEXT_API_TARGET=http://127.0.0.1:8000 \
E2E_ARTIFACT_DIR=../test-results/browser-local/evidence \
npm run test:e2e -- e2e/data_product --update-snapshots=none --output=../test-results/browser-local/results
```

Use an isolated test API/database for live integration fixtures. Recorded
catalogue tests intercept their API reads; unknown requests remain errors. Tests
that require an explicit live session or disposable domain fixture remain opt-in.
When a local proxy is configured, include localhost and 127.0.0.1 in `NO_PROXY`.

Capture new evidence outside `docs/design/`. Reference designs must not be
replaced by a test run. Review intentional screenshot baseline changes against
the rendered application and current design contract before updating an image.
Use Linux Chromium for checks with committed `-linux.png` baselines. When the
browser runs in a container, serve the development app on a loopback URL inside
that container or use HTTPS so browser APIs that require a secure context still
work.

Some historical audits depended on captures that were never versioned. Their
original comparisons cannot be recreated from today's application. Current
functional, accessibility, color and responsive checks still run. To enable the
historical comparisons, provide their original inputs explicitly:

| Input                              | Purpose                                                                                                                                                                                   |
| ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ORANGE_THEME_NATIVE_RESPONSES`    | Additional recorded API responses; optional because versioned page-header and hero fixtures are the default.                                                                              |
| `ORANGE_THEME_ROUTE_CAPTURE`       | Original route inventory for the application-wide orange-theme audit.                                                                                                                     |
| `ORANGE_THEME_STYLE_BASELINE`      | Original style measurements associated with that route inventory.                                                                                                                         |
| `EXTERNAL_APPS_BASELINE`           | Historical External apps geometry JSON. Without this file the test checks current dialog dimensions, form height and overflow.                                                            |
| `ENTITY_COLOR_BASELINE_ROOT`       | Absolute directory containing original `measurements/before/` and `screenshots/before/` captures. Without it, current entity checks run with an explicit unavailable-baseline annotation. |
| `TABLE_OF_CONTEXT_PHASE1_SESSION`  | Session fixture required by the opt-in historical layout audit.                                                                                                                           |
| `TABLE_OF_CONTEXT_PHASE1_BASELINE` | Original layout measurements; defaults to the historical audit path when a session is supplied.                                                                                           |

Unavailable historical comparisons are not passing pixel-regression evidence.
Do not manufacture inputs or copy current screenshots into historical baselines.

Live Source System create/scan acceptance tests require
`TABLE_OF_CONTEXT_SOURCE_ACCEPTANCE=1`, an explicit loopback `*_test` MySQL
configuration and an API using that same isolated database. They remain opt-in
when those fixtures are not configured; the default run never discovers a local
database connection implicitly.

The current screenshot baselines follow the Calm Enterprise workspace contract:
neutral entry actions, entity-colored content icons, adaptive navigation and
account destinations in the profile disclosure. Original designs under
`docs/design/` remain separate from these executable regression baselines.

## Frontend regression gate

Run `npm run test:ux-gate` from client with the locked Playwright Chromium installed.
Playwright starts one local Vite server on port 18570. If Vite is already running,
set `E2E_BASE_URL` to its loopback URL. Use `PLAYWRIGHT_SERVER_PORT` to choose another
free port. CI sets `AXE_CORE_PATH` to an isolated axe-core 4.14.1 axe.min.js for
additional contrast checks. Computed contrast assertions always run.

The gate and direct Playwright runs use the same Linux Chromium references beside
`shared/ux-regression.spec.mjs`. The gate disables snapshot writes. A soft pixel
assertion fails the run while allowing the remaining workflow checks to execute.
Keep the 0.002 pixel ratio tolerance. Diagnose changes using expected, actual and
diff images under `test-results/frontend-ux/gate` before proposing a new reference.

### Reviewed workspace references

The broader `test:visual` suite versions references separately for each spec.
The orange workspace v10 screenshots cover ten pages at 1440 and 1920 pixels.
Search and Tag results also check the 8px gap between title and description.
Discover v10 captures the bundled photo at `90% auto` aligned to `100% 70%`
on desktop. At 768px and below the photo uses `cover` with a `65% 50%` focal point.

The `ux-regression.spec.mjs` workspace-v10 fixtures capture the pre-recovery application at Git revision
`3822a42f47f9067ea7f3fe21489f182b0a2ff4c7` with the recorded catalogue.
These comparisons preserve its shipped layout and default blue branding.
The older files remain historical evidence. No Git history is needed to run tests.

| Checkpoint                       | Reason for the selected reference                                     |
| -------------------------------- | --------------------------------------------------------------------- |
| Table 1440                       | Workspace v11 uses shared 54px inventory headings                     |
| Table 1920                       | Workspace v11 keeps the shared headings on the capped table           |
| Error retry light                | Current light header and action palette with the retry message intact |
| Error retry dark                 | Corresponding dark header and focused retry state                     |
| Loading                          | Current header and action palette above the pending catalogue         |
| Empty                            | Current empty-state copy, spacing and creation action                 |
| Editing dialog                   | Current CDE filters and branded backdrop behind the designation form  |
| Filtered search                  | Workspace v11 uses the 28px icon and 8px title gap                    |
| Detail                           | Workspace v15 uses compact asset cells and content-sized columns      |
| Graph workspace                  | Current node arrangement, connections, legend and minimap             |
| Dirty confirmation 1440 and 1920 | Shared-frame v8 aligns the heading, body and separate footer          |
