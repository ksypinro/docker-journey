#!/bin/sh
# Stop the native web processes before export. Leave both native DBs running.
set -eu
cd "$(dirname "$0")/.."
backup=$(mktemp -d "$(pwd)/native-export.XXXXXX")
PGPASSWORD=catalog_dev pg_dump -h 127.0.0.1 -p 5433 -U catalog_app -d catalog -Fc > "$backup/catalog.dump"
PGPASSWORD=orders_dev pg_dump -h 127.0.0.1 -p 5434 -U orders_app -d orders -Fc > "$backup/orders.dump"
printf 'Native exports: %s\n' "$backup"
