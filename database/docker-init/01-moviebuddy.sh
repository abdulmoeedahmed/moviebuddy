#!/bin/sh
# First start of the database container (docker-compose.yml): build the
# MovieBuddy database, then create the API's own login with only the rights it
# needs (read and write rows; it can't drop tables, change the schema or create
# roles). The postgres superuser is never used by the API.
set -eu

psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d postgres -f /moviebuddy-db/setup.sql

psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d moviebuddy \
     -v app_password="$APP_DB_PASSWORD" <<'SQL'
SELECT format('CREATE ROLE moviebuddy_app LOGIN PASSWORD %L', :'app_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'moviebuddy_app') \gexec

REVOKE ALL ON DATABASE moviebuddy FROM PUBLIC;
GRANT CONNECT ON DATABASE moviebuddy TO moviebuddy_app;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO moviebuddy_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO moviebuddy_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO moviebuddy_app;
SQL
