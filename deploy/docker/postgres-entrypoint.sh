#!/bin/sh
set -eu

# The upstream entrypoint drops to postgres. libpq requires owner-only key permissions.
install -o postgres -g postgres -m 0600 /run/secrets/db_key /tmp/toc-db.key
install -o postgres -g postgres -m 0644 /run/secrets/db_cert /tmp/toc-db.crt
install -m 0644 /opt/toc-init-source.sh /docker-entrypoint-initdb.d/10-toc.sh
exec docker-entrypoint.sh postgres -c hba_file=/opt/toc-pg_hba.conf -c ssl=on -c ssl_cert_file=/tmp/toc-db.crt -c ssl_key_file=/tmp/toc-db.key
