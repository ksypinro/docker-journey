#!/bin/sh
# Restore only into empty workshop databases. Existing tables cause an abort.
set -eu
cd "$(dirname "$0")/.."
backup=${1:?Pass the absolute native-export directory printed by export-native.sh}
for role in catalog orders; do
  test -s "$backup/$role.dump"
  tables=$(docker compose exec -T "$role-db" psql -U pilot_admin -d "$role" -Atc "SELECT count(*) FROM pg_tables WHERE schemaname='public'")
  if [ "$tables" != 0 ]; then echo "$role database is not empty; refusing restore" >&2; exit 1; fi
done
for role in catalog orders; do
  docker compose exec -T "$role-db" pg_restore --exit-on-error --single-transaction \
    --no-owner --role="${role}_app" -U pilot_admin -d "$role" < "$backup/$role.dump"
done
