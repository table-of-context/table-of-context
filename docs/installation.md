# Local installation

[Documentation](README.md) · [Troubleshooting](troubleshooting.md#local-installation-and-startup)

Use this guide to start an empty Table of Context and sign in locally. Begin in the
Table of Context source directory, which contains `client/`, `server/` and
`scripts/`. For a hosted service, use the [deployment guide](deployment.md).

## Prerequisites

| Tool | What to install |
| --- | --- |
| Operating system | macOS or Ubuntu. On Windows 11, use Ubuntu in WSL 2. |
| Node.js and npm | Use Node 24 LTS, version 24.15.0 or newer in the 24 series. The client also accepts 22.22.2 or newer in the 22 series and Node 26 or newer. [Node.js downloads](https://nodejs.org/en/download) |
| uv and Python | Put uv on your PATH. The guided installer selects Python 3.12 through uv. If interpreter downloads are restricted, provide Python 3.12 and set `UV_PYTHON_DOWNLOADS=never`. [Install uv](https://docs.astral.sh/uv/getting-started/installation/) · [Manage Python with uv](https://docs.astral.sh/uv/guides/install-python/) |
| Database | Use Docker Compose v2 with `up --wait` support for automatic setup, or install and start PostgreSQL 16 or newer with ICU and the `unaccent` and `pg_trgm` extensions available. [PostgreSQL packages](https://www.postgresql.org/download/) |
| Bash and curl | Run the helper in Bash 3.2 or newer with curl available on PATH. |

Use the [macOS setup notes](install-osx-setup.md) or
[Windows and WSL setup notes](install-windows11-setup.md) for platform details.
The first dependency install requires access to the configured Python and npm
package sources.

## Automatic local setup

Run `npm run setup`, then `npm run dev`. Docker supplies PostgreSQL only.
The development project (`toc-dev`) binds to 127.0.0.1:55433. After a reboot
or `npm run db:stop`, use `npm run db:start` before starting the servers.
Rerun setup after dependency changes or use `npm run db:migrate` for schema
updates. Back up existing data before migrations. A pre-existing manual
`server/.env` continues to use its configured local database.

For a Docker-only evaluation, `docker compose up -d` runs the built UI and
API together on 127.0.0.1:8080 in project `toc-local`. Check
`docker compose logs app` for startup errors. Use `docker compose up -d --build`
after changing source. The evaluation database has no published host port.
Keep the credentials and data volumes together. Deleting the volumes loses
the database and its encryption key.

For port conflicts, copy [the root example](../.env.example) to `.env` and
change `TOC_HTTP_PORT` (evaluation) or `TOC_DB_PORT` (development) before
first use. If changing the database port later, update `DB_PORT` in
`server/.env` too and run `npm run db:start`. Keep application credentials
in `server/.env` with permissions 600. Never commit either file.

### Use an existing PostgreSQL server

On Ubuntu, if your configured package source provides PostgreSQL 16 or newer,
install the service and its extensions with
`sudo apt install postgresql postgresql-contrib curl`. Check the version with
`psql --version` and the listener with `pg_isready`. If your distribution
offers an older major, choose packages for a supported major.
[PostgreSQL packages for Ubuntu](https://www.postgresql.org/download/linux/ubuntu/)

## PostgreSQL

Open `psql` as a local PostgreSQL administrator, for example
`sudo -u postgres psql` on Ubuntu. Create a login role and an empty database.

```sql
CREATE ROLE catalog LOGIN;
\password catalog
CREATE DATABASE catalog OWNER catalog ENCODING 'UTF8';
```

Run `npm run setup -- --existing-db` and enter the connection details when prompted, then `npm run dev`. Existing settings are preserved. Use a separate database
such as `catalog_demo` for demo data and a database ending in `_test`
for integration tests. If the migration role cannot install trusted
extensions, ask the database administrator to enable `unaccent` and
`pg_trgm` in the target database. The application role does not need
cluster superuser privileges.

## Guided first install (Ubuntu and macOS)

Run from the source directory in an interactive terminal.

```bash
bash scripts/first-install.sh
```

The helper checks the local development configuration, creates a private
`server/.env` when needed, installs locked dependencies, applies Alembic
migrations and verifies the API, client and Vite proxy. It preserves any existing
configuration and encryption key. Back up existing local data before running
migrations. The installer accepts only local PostgreSQL in development mode.

Open the printed client URL, normally `http://127.0.0.1:8080`. Keep the terminal
open while using Table of Context. Press Ctrl+C to stop both servers. The installer
prints a private log directory with `api.log` and `client.log`.

| If you want to… | Run |
| --- | --- |
| Check an existing setup without installing, migrating or starting servers | `bash scripts/first-install.sh --check` |
| Verify installation and startup on temporary ports, then stop both servers | `bash scripts/first-install.sh --smoke-test` |
| Use different ports and keep existing listeners running | `bash scripts/first-install.sh --api-port 18000 --client-port 18080` |
| Reuse already provisioned Python packages | Add `--skip-python-install` |

Smoke tests choose unused loopback ports for the API and client. Pass
`--api-port` or `--client-port` if a check requires a specific address.
An occupied explicit port fails with guidance, and existing listeners stay
running. Combine `--smoke-test --run-only` to verify startup against an
already migrated local development database without reinstalling packages.

### Sign in for the first time

For an empty development database, create an administrator from a second
terminal. The command prompts for a password and refuses to replace an
existing administrator.

```bash
cd server
uv run --no-sync python -m scripts.container_admin local-admin admin@example.test
```

Select **Sign in** at the printed client address and enter the username and
password. For a populated
example with its own local administrator, follow the
[demo guide](demo-data.md) instead of creating accounts in the demo database.

## Server setup

Use these manual steps if you already manage your runtimes or need to inspect
each stage. From the source directory:

```bash
cd server
uv sync --locked --python 3.12
```

For a new installation, copy `.env.example` to `.env` and protect it with
`chmod 600 .env`. Set `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` and
`DB_PASSWORD`. Generate the new installation's key and save it as
`ENCRYPTION_KEY` in `.env`.

```bash
uv run --no-sync python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
```

Existing installations must retain their original key to read encrypted
connector credentials and preserve session signing. Shell environment
variables take precedence over `.env`. Check the effective database settings
before running any migration or seed.

Use public PyPI and npm or configure your approved package mirror and certificate
trust.
Optional AI, indexing and single sign-on have separate configuration.
[Semantic indexing](semantic-indexing.md) · [OIDC configuration](oidc-authentication.md) · [Operations](operations-runbook.md)

## Database migrations and demo data

From the repository root, use the following commands for a disposable local
development database configured in `server/.env`.

```bash
npm run db:migrate
npm run db:seed
```

Seeding checks the migration revision and loads all 22 stages of synthetic data.
It writes to the configured database and does not reset it. Save the initial
`john.doe` password when printed. Use `npm run demo` instead to keep synthetic
data in its own Docker database. [Demo details](demo-data.md)

To inspect migrations manually from `server/`, run

```bash
uv run --no-sync alembic upgrade head
uv run --no-sync alembic current
uv run --no-sync alembic heads
```

The current revision should match the shipped head. The migration history
initializes PostgreSQL and supplies the default technical metamodel.
Database conversion, retained catalogue upgrades and destructive rebuilds
require separate operator decisions. [Migration workflow](../server/migrations/README.md)

### Single command for the full demo

Run the following only after selecting and migrating a disposable development
database. The [demo reference](demo-data.md) explains what it adds and how to
verify completion.

```bash
uv run --no-sync python -m scripts.seed_demo --confirm
```

## Run locally

After [first-time setup](#guided-first-install-ubuntu-and-macos), run this
from the project root on Ubuntu or macOS:

```bash
npm run dev
```

The shortcut uses your existing `server/.env`, installed dependencies and
migrated local PostgreSQL database. It starts the API and client with hot
reload. Press Ctrl+C to stop both. To work around occupied ports, run:

```bash
npm run dev -- --api-port 18000 --client-port 18080
```

The shortcut sets the client proxy to the selected API port. Run the
[installer](#guided-first-install-ubuntu-and-macos) again when you need to
apply migrations or install updated dependencies. Set up optional services
separately. [Qdrant setup](semantic-indexing.md#configure-a-local-vector-store) ·
[Streamlit agent demo](../demo/README.md#run-locally)

### Run the API and client in separate terminals

From the repository root, run `npm run dev:backend` and `npm run dev:frontend` in separate terminals. For manual control, run the API from `server/`:

```bash
uv run --no-sync uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Run the client from `client/` in a second terminal:

```bash
npm ci
npm run dev -- --host 127.0.0.1 --port 8080 --strictPort
```

On macOS, the lockfile includes the optional `fsevents` file watcher. The client
package policy explicitly disables its install script. The locked package
already includes the native watcher, so it remains available to Vite.

Open [Table of Context](http://127.0.0.1:8080) or the
[interactive API docs](http://127.0.0.1:8000/docs). The client forwards
`/api` to the backend. When changing the API port, set the client's proxy
target to match. For example, start the API with `--port 18000` and run:

```bash
TABLE_OF_CONTEXT_API_TARGET=http://127.0.0.1:18000 \
  npm run dev -- --host 127.0.0.1 --port 18080 --strictPort
```

Use the same client hostname each time to keep the browser session predictable.
The basic install works without external model, vector search or identity
providers.

### Verify the test environment

With Docker running, return to the repository root and run `npm run test:fast`.
The smoke tests use a separate `toc-test` Compose project and ignore `server/.env`.
Even if development uses an existing PostgreSQL server, the root server test
commands require Docker Compose. For direct pytest on a separately configured
test database, see the [server test guide](../server/tests/README.md).

For browser checks, install the browser version pinned by the client dependencies
with `(cd client && node_modules/.bin/playwright install chromium)`. Then
[choose a test run](development.md#choosing-a-test-run).
