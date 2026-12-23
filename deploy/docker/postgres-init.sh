#!/bin/sh
set -eu
# psql quotes password data on the server side without placing it on the process command line.
TOC_RUNTIME_PASSWORD=$(cat /run/secrets/runtime_password)
TOC_MIGRATION_PASSWORD=$(cat /run/secrets/migration_password)
export TOC_RUNTIME_PASSWORD TOC_MIGRATION_PASSWORD
psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set ON_ERROR_STOP=1 <<'SQL'
\getenv runtime_password TOC_RUNTIME_PASSWORD
\getenv migration_password TOC_MIGRATION_PASSWORD
CREATE ROLE toc_migration LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'migration_password';
CREATE ROLE toc_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'runtime_password';
ALTER DATABASE catalog OWNER TO toc_migration;
REVOKE CONNECT ON DATABASE catalog FROM PUBLIC;
GRANT CONNECT ON DATABASE catalog TO toc_runtime;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO toc_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE toc_migration IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO toc_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE toc_migration IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO toc_runtime;
SQL
