#!/bin/sh
# A fresh database inside the pilot's Orders instance is a restore drill,
# not a demonstration of recovery from losing that instance or its host.
set -eu
cd "$(dirname "$0")/.."
archive=${1:?Pass an orders.dump path from backup-orders.sh}
test -s "$archive"
target="restore_$(date +%s)_$$"
docker compose exec -T orders-db createdb -U pilot_admin "$target"
docker compose exec -T orders-db pg_restore --exit-on-error --single-transaction \
  --no-owner -U pilot_admin -d "$target" < "$archive"
docker compose exec -T orders-db psql -v ON_ERROR_STOP=1 -U pilot_admin -d "$target" \
  -c 'SELECT count(*) AS restored_orders, coalesce(sum(quantity*unit_price_cents),0) AS total_cents FROM orders'
printf 'Restored database retained for inspection: %s\n' "$target"
