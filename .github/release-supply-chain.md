# Release supply-chain review

Prepare the source release, including the Streamlit demo source and its lock.
Keep installed environments, compiled frontend output, wheels, images,
downloaded drivers, downloaded models and volumes outside that export.
Retain notices for bundled third-party material. [Bundled material notices](../README.md#third-party-notices)

## First public release

Publish the reviewed source export. Keep the prebuilt Linux image, standalone
frontend bundles, wheels, model weights, native SDKs and downloaded Unity
artifacts out of the first release. Build recipes, lockfiles, notices and
reviewed documentation images belong in the source review.

Run the export guard from the review checkout against the **exact unpacked
public selection**, before adding Git metadata. Table of Context CI also runs it
against the tracked source tree.

```bash
python3.12 scripts/check-source-export.py "$EXPORT_DIR"
```

The guard requires the dependency lockfiles and rejects local environment
files, generated directories, symlinks, common distribution formats and binary
signatures. The checked-in `.env.example` templates are allowed. Review the
manifest separately for unusual or renamed files and verify that retained
images and documents are approved. Run the guard before initializing the new
repository and again against an archive of the proposed first commit. This
second check catches a file omitted by ignore rules during staging.

## Advisory coverage

Check production, development and optional dependencies separately for each supported platform. Review the exact runtime wheels and bundled native libraries as well as package metadata. Keep dated results with the private release records.

## Redistribution dispositions

| Component | Source release and separate distribution |
| --- | --- |
| npm and PyPI packages | Publish dependency references in the lockfiles. The npm development graph includes MPL-2.0 and alternative licenses including EPL-2.0 or GPL-3.0-or-later. If distributing a build, check the selected wheels and emitted JavaScript and CSS, keep applicable notices and review any source availability obligations. Registry metadata describes declared licenses. The exact files govern redistribution. |
| MySQL Connector/Python 26.10.0 | The exact installed wheel's license declares GPLv2, an additional linking permission and the Universal FOSS Exception 1.0. Operators install it from the lock. Review the exception and the bundled libraries before distributing a preinstalled backend. [Oracle license text](https://github.com/mysql/mysql-connector-python/blob/trunk/LICENSE.txt) |
| psycopg and psycopg-binary 3.3.9 | Both declare LGPL-3.0-only. For binaries, preserve licenses, determine applicable LGPL obligations and inventory libpq and other linked or embedded libraries for the target wheel. |
| pyodbc and Microsoft ODBC Driver | pyodbc 5.5.0 declares MIT-0. Microsoft ODBC Driver is a separate operator-installed dependency. Before bundling it, review the Microsoft terms for the exact OS, driver and installer. Inventory the driver manager and its libraries. [Microsoft driver downloads and platform details](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server) |
| oracledb and Oracle Instant Client | The oracledb 26.2.0 wheel declares UPL-1.0 or Apache-2.0. Preserve its license, NOTICE and third-party licenses if redistributed. Treat the optional Oracle Instant Client as a separate review of the exact distribution terms. [Oracle Instant Client distribution agreement](https://www.oracle.com/downloads/licenses/instant-client-lic.html) |
| Qwen embedding model | The example pins revision 97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3, declared Apache-2.0 by the publisher. Keep the weights outside the source export. A model distribution requires exact file hashes, attribution and a separate tokenizer and runtime review. [Pinned model snapshot](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B/tree/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3) |

## Review packaged software

- Verify the provenance and advisory coverage of the exact Torch CPU wheel and Qdrant binary selected for distribution.
- Keep the Unity Catalog development environment on loopback with synthetic data. Review the final image, runtime classpath and shipped licenses before distributing it.
- Inventory the operating system, database image and native packages for each deployment target. Check the actual CI runner and third-party actions separately.
- Scan the final Linux archive and record how each high or critical finding was addressed before distributing an image.

## Verify the exact release candidate

1. Record the source export digest, hashes of dependency inputs, OS,
   architecture and exact interpreter and tool versions. Compare the export
   with the reviewed publishable file list. Check the export for environments,
   compiled packages, binary archives and downloaded models.
2. Run `npm sbom --package-lock-only --sbom-format cyclonedx` from `client/`
   for the build tree and repeat with `--omit=dev`. Run `npm audit --json`.
   Apply platform constraints or enumerate a clean install for each target.
3. From `server/`, run `uv export --locked --offline --no-emit-project
   --format cyclonedx1.5` with `--no-dev`, `--group dev`, and
   `--no-dev --extra model-runtime` in separate runs. Export each profile again
   with `--format pylock.toml`. Use `uv pip sync --dry-run --require-hashes
   --only-binary=:all: --python-platform <target> --target <empty-dir>
   <pylock-file>` to determine each target's wheel set. Repeat against
   `demo/requirements.lock.txt` for the demo. Specify the target interpreter
   and, for Apple wheels, the macOS deployment floor.
4. Run the exact-version OSV check from the review checkout. Pass the exported
   source directory as the first argument and keep the JSON receipt outside
   the export.

   ```bash
   python3.12 scripts/review-source-dependencies.py "$EXPORT_DIR" \
     test-results/release/source-advisories.json
   ```

   The receipt hashes the manifests and locks and inventories their public
   package coordinates. Resolve any matches and investigate an incomplete
   receipt. Use `--offline` to inventory without contacting OSV. That mode
   records `inventory-only`. The union covers all lock variants. Use steps 2
   and 3 to establish the actual target contents, and retain version-specific
   license evidence for each profile.
5. For each binary or image being published, inventory the actual assembled
   files. Scan image layers and OS packages by digest, native libraries by build
   and version, and bundled Java, JavaScript and model files from the artifact
   itself. For the Linux TOC image, the acceptance workflow records the
   archive SHA-256, Trivy version and database metadata, vulnerability and
   license reports, a CycloneDX SBOM and a redacted secret finding count.
   Review the licenses and notices against the exact artifact before approval.
   PostgreSQL and Nginx are separately pinned deployment images. Inventory
   and scan the exact platform digests if including them in a distribution
   or qualifying the full deployment. Keep approvals scoped to the artifacts
   and target platforms actually reviewed.

### Approve a binary distribution separately

For Linux, download `docker-acceptance` from the exact native workflow run and
verify the receipt files with `sha256sum -c binary-review-sha256.txt` from its
`security/` directory. Compare the original archive's SHA-256 with
`binary-review-subject.json`. Record the reviewed image ID, platform, source
revision, workflow revision and the advisory database date. If publishing to
a registry, record the published platform manifest digest and verify it resolves
to the reviewed image configuration and layers. Requalify each rebuilt artifact.

The workflow records `pending-binary-review` even when the operational drills
pass. To approve distribution, complete these checks for that exact subject:

1. Review `advisory-review.tsv` and the full vulnerability report. Resolve
   applicable Critical findings before distribution. Resolve applicable High
   findings or record a time-limited exception with a reviewer, rationale and
   mitigations. Investigate Unknown severity results. Check current upstream or
   distribution advisories for fixes, especially when Trivy's fixed version is empty.
2. Verify the SBOM covers the files actually shipped, including OS packages,
   wheel-embedded libraries, emitted frontend bundles, and any optional
   artifacts. Add inventory evidence for gaps. Verify license and notice files
   inside the artifact and satisfy any redistribution obligations. The TOC
   image includes the project MIT license. Third-party terms are reviewed separately.
3. Keep the reviewed archive hash, provenance, report checksums, dispositions,
   reviewer and approval date together. Repeat the review for each target, for
   deployment images included alongside TOC, and for newly bundled components.

### Secret and disclosure review

Scan the exact source-only export and any reachable Git history independently,
locally and without contacting providers. Run a trusted Gitleaks binary with
`--redact=100 --ignore-gitleaks-allow --max-archive-depth 2 --max-decode-depth 3`
in both scans:

```bash
gitleaks dir --redact=100 --ignore-gitleaks-allow --max-archive-depth 2 --max-decode-depth 3 "$EXPORT_DIR"
gitleaks git --log-opts='--all --full-history' --redact=100 --ignore-gitleaks-allow --max-archive-depth 2 --max-decode-depth 3 "$SOURCE_CHECKOUT"
```

Record the scanner version, date, exact export digest, scan exit status and
disposition of each match. Keep the report outside the export. Record only the
finding category, relative path, line and disposition. Review fixture values,
hostnames, identity and subscription IDs, screenshots and embedded files
independently. Inspect binary metadata and visible image content. Verify that
the export omits repository metadata, ignored local files, credential mounts,
OS sidecars and generated evidence. Repeat the inventory and the secret scan
after sanitization. If history is retained, independently review its findings
before transferring it.

If a value might be a live secret, stop publication and have its owner revoke
or rotate it. Review downstream copies, logs and access records without using
the value in a request. Remove it from the candidate and keep credential values
out of reports, tickets and logs. Review any copy of a released artifact
separately.

Match the reviewed inputs and rerun the relevant checks against the sanitized
export before publication. Review each binary or image separately.

## Package a release

Build backend artifacts from the source directory. Use Python 3.12 and uv on
PATH. Assembly needs access to a package source with the locked runtime wheels
for the target operating system and architecture. The frontend build also needs
a supported Node.js/npm pair and access to its locked packages. Supply database
settings only for the isolated startup test.

```bash
uv run --no-project --python 3.12 python server/scripts/package_release.py --output /tmp/table-of-context-release-a
uv run --no-project --python 3.12 python server/scripts/package_release.py --output /tmp/table-of-context-release-b
cmp /tmp/table-of-context-release-a/dependency-manifest.json /tmp/table-of-context-release-b/dependency-manifest.json
```

Choose new output paths: existing artifacts are never overwritten. Add
`--extra model-runtime` to **both** commands for the optional local model runtime.
The default is runtime dependencies only, without the dev group. Locked, offline
uv export retains markers, direct wheel URLs and hashes, including the explicitly
scoped Linux CPU Torch source. Hash-verified, wheel-only `uv pip sync` installs
that export; there is no independent unlocked `pip install` or source-build
dependency resolution. Unsupported wheel/platform combinations fail rather than
silently selecting different versions. CI's `uv sync --locked --group dev` uses
the same canonical lock; deployment validates the actual runtime artifact.

The deterministic manifest records the lock hash, Python patch version,
implementation, OS, architecture, extras, and sorted installed name/version pairs.
Equivalent selections must match byte-for-byte. Different Python/platform markers
and native wheels can legitimately change the manifest; qualify each target
separately and compare like-for-like. Before publishing a release, follow the
[supply-chain review](#verify-the-exact-release-candidate) for the exact source export or
binary artifact. This is dependency reproducibility, not
byte-identical compiled wheels, frontend or Qdrant binaries.

Only application code/resources, migrations, scripts, certificates and release
configuration are copied. Local `.env`, environments, tests, caches and retained
data are excluded. The source lock and exported runtime lock are retained.
Disable App Service/Oryx build automation (`SCM_DO_BUILD_DURING_DEPLOYMENT=false`,
`ENABLE_ORYX_BUILD=false`) so it does not re-resolve the shipped pyproject.
Supply runtime configuration through deployment secrets, not artifact `.env`.

Assembly validates application creation, OpenAPI, all migration imports and the
installed manifest in a clean interpreter using **only artifact dependencies**.
This import check uses synthetic database settings and does not connect to
PostgreSQL.
For real isolated startup, provide connection settings for a loopback PostgreSQL
16+ database whose name ends in `_test`, then run:

```bash
uv run --no-project --python 3.12 python server/scripts/validate_release.py /tmp/table-of-context-release-a --startup
```

The validator creates and removes only a uniquely owned test schema, applies
the complete migrations transactionally, and checks preflight, real lifespan,
health and OpenAPI. It never resets the database or reads the public catalogue.
Workers/model downloads/provider calls are opted out during this smoke check;
production queues and provider readiness still require their existing checks.
A deployment pipeline can compare two manifests and run this check against a disposable
PostgreSQL service before any deployment action.

For package downloads, the packager uses the documented `UV_NATIVE_TLS=true` system
trust setting; an approved `SSL_CERT_FILE` is retained. Never disable certificate
verification; packaging rejects `UV_INSECURE_HOST`. If public downloads are inaccessible, pass `--index-url` with the
approved HTTPS mirror and provide `UV_INDEX_CORPORATE_USERNAME` /
`UV_INDEX_CORPORATE_PASSWORD` through the established secret configuration.
The mirror receives a locked, hashed requirements export instead of direct public
wheel URLs and must supply identical hashes (including CPU model wheels).
Credentials never enter command URLs, the lock or manifest. HTTP 403 is an
access/authorization failure, not a reason to bypass TLS or change versions.
Configure registry credentials and certificate trust in the operator environment. [Server setup](../docs/installation.md#server-setup)

## Build a Docker archive

Maintainers can build the archive from a reviewed source checkout:

```bash
docker buildx build --platform linux/amd64 --load \
  --build-arg TOC_REVISION="$(git rev-parse HEAD)" \
  --build-arg TOC_VERSION=0.1.0 -t toc-local:release .
docker save --platform linux/amd64 -o toc-linux-amd64.tar toc-local:release
sha256sum toc-linux-amd64.tar
```

The build uses `npm ci` and wheel-only `uv sync --locked --no-dev`. Image
assembly requires public package availability, the pinned base images and the
source. PostgreSQL, dotenv, encryption secrets and providers enter at runtime.
The image includes its Python dependency manifest at
`/opt/toc/dependency-manifest.json`. To update base images, resolve the new
multi-platform digest, review it, rerun the independent-build comparison and
qualify the new artifact with the full acceptance suite. Review the artifact's
SBOM and redistribution obligations separately from the source release.
[Release supply-chain review](#verify-the-exact-release-candidate)

## Docker acceptance checks

Use `deploy/docker/acceptance.sh IMAGE NEW_OUTPUT_DIR smoke` for install, health,
TLS and port checks. Use `drills` for isolated functional and recovery tests.
This harness creates and tears down its own projects, volumes and credentials.
It consumes an image already loaded in Docker. For browser tests, build
`toc-local:acceptance-browser` with `docker build -t toc-local:acceptance-browser - < deploy/docker/browser.Dockerfile`,
install the locked client development dependencies and set `TOC_TEST_BROWSER=1`.
The browser imports the disposable CA into its own trust store. Supply
`TOC_TEST_BASELINE_IMAGE` to qualify upgrade and rollback against an explicit
prior image. The output log identifies skipped optional scenarios.

Independent acceptance loads the exact archive on a second native Linux
x86-64 environment with fresh project volumes. When dispatching Linux Docker
acceptance, supply the reviewed commit SHA as `release_revision` if it differs
from the workflow commit. Set `baseline_revision` to a known prior commit with
the same migration definitions to qualify an in-place upgrade and image-only
rollback. Without an explicit baseline, the workflow uses the parent commit
only when its migration definitions match. A fresh-install rebaseline still
runs installation, persistence and restore checks and records that the
upgrade and image rollback scenarios were skipped. Record the revisions,
platform, image ID, archive checksum, scenario outcomes and recovery timings.
Distribution of a built image requires a separate artifact-specific review.
[Release checklist](#verify-the-exact-release-candidate) · [Binary approval](#approve-a-binary-distribution-separately)
