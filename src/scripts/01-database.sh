#!/bin/sh
# Sourced exactly once by the official PostgreSQL image on a new volume.
set -eu
export WKG_INIT_PASS="$(cat /run/secrets/pg_app)"
psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set ON_ERROR_STOP=1 <<'SQL'
\getenv wkg_pass WKG_INIT_PASS
CREATE ROLE wkg LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'wkg_pass';
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO wkg;
SQL
unset WKG_INIT_PASS
