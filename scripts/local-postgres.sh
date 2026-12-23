#!/usr/bin/env bash
# The official image runs this once as postgres, only for an empty data volume.
(
    set -euo pipefail
    umask 077
    head -c 32 /dev/urandom | base64 > /run/toc/password
    head -c 32 /dev/urandom | base64 | tr '+/' '-_' > /run/toc/key
    export CATALOG_PASSWORD="$(cat /run/toc/password)"
    psql -v ON_ERROR_STOP=1 --username postgres --dbname postgres <<'SQL'
\getenv password CATALOG_PASSWORD
CREATE ROLE catalog LOGIN PASSWORD :'password';
CREATE DATABASE catalog OWNER catalog;
CREATE DATABASE catalog_demo OWNER catalog;
CREATE DATABASE catalog_test OWNER catalog;
SQL
    # The unprivileged application container reads this dedicated volume read-only.
    chmod 444 /run/toc/password /run/toc/key
)
