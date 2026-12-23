#!/usr/bin/env bash
# Host-side commands. Keep evaluation, development, demo and tests in distinct projects.
set -Eeuo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/first-install.sh"
cd "$PROJECT_ROOT"

local_compose() {
    docker compose -p "toc-$profile" -f "$PROJECT_ROOT/compose.yaml" -f "$PROJECT_ROOT/scripts/local-db.yaml" "$@"
}

start_database() {
    command -v docker >/dev/null || fail 'Install Docker Compose or use npm run setup -- --existing-db with local PostgreSQL 16+.'
    local_compose up -d --wait db
}

database_settings() {
    local address
    address=$(local_compose port db 5432)
    [[ "$address" =~ ^127\.0\.0\.1:[1-9][0-9]*$ ]] || fail 'PostgreSQL port unavailable. Check for an occupied port and see docs/installation.md.'
    DB_PORT=${address##*:}
    DB_PASSWORD=$(local_compose exec -T db cat /run/toc/password)
    ENCRYPTION_KEY=$(local_compose exec -T db cat /run/toc/key)
    test -n "$DB_PASSWORD" && test -n "$ENCRYPTION_KEY" || fail 'Missing local credentials.'
}

profile=dev
case "$1" in
    start) start_database ;;
    stop) local_compose stop db ;;
    provision)
        start_database
        if [[ ! -e server/.env ]]; then
            database_settings
            # Exclusive creation also preserves a file created concurrently.
            (
                set -C
                printf '# Managed by Table of Context Compose\nENV=DEVELOPMENT\nDB_HOST=127.0.0.1\nDB_PORT=%s\nDB_NAME=catalog\nDB_USER=catalog\nDB_PASSWORD=%s\nENCRYPTION_KEY=%s\n' \
                    "$DB_PORT" "$DB_PASSWORD" "$ENCRYPTION_KEY" > server/.env
            )
        fi
        ;;
    demo|test)
        profile=$1
        shift
        test -x server/.venv/bin/python || fail 'Run npm run setup first.'
        # The catalogue saves the demo source endpoint, so it must survive restarts.
        if [[ "$profile" == demo ]]; then
            API_PORT=18000
            CLIENT_PORT=18080
            select_ports >/dev/null
            export TOC_DB_PORT=${TOC_DEMO_DB_PORT:-55434}
        else
            export TOC_DB_PORT=0
        fi
        start_database
        database_settings
        export DB_PORT DB_PASSWORD ENCRYPTION_KEY DB_HOST=127.0.0.1 DB_USER=catalog
        export ENV=DEVELOPMENT DB_NAME="catalog_$profile" PYTHON_DOTENV_DISABLED=1
        cd server
        if [[ "$profile" == test ]]; then
            export ENV=test AUTH_MODE=local OIDC_ENABLED=false OPENAI_API_KEY=
            export EMBEDDING_MODEL_DOWNLOAD_ENABLED=false EMBEDDING_MODEL_LOCAL_FILES_ONLY=true
            export EMBEDDING_MODEL_LOAD_ON_STARTUP=false EMBEDDING_MODEL_DOWNLOAD_ON_STARTUP=false
            if [[ "${1:-}" == --browser ]]; then
                shift
                exec uv run --no-sync python -m scripts.browser_tests "$@"
            fi
            if [[ "${1:-}" == --plan ]]; then
                shift
                exec uv run --no-sync python -m scripts.test_workers "$@"
            fi
            exec uv run --no-sync pytest "$@"
        fi
        uv run --no-sync alembic upgrade head
        if ! local_compose exec -T db test -f /var/lib/postgresql/data/.toc-demo-complete; then
            seed_database
            local_compose exec -T -u postgres db touch /var/lib/postgresql/data/.toc-demo-complete
        fi
        start_servers
        ;;
    *) fail 'Unknown local command.' ;;
esac
