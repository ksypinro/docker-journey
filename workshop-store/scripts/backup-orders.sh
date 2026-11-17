#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p backups
backup=$(mktemp -d "$(pwd)/backups/orders.XXXXXX")
docker compose exec -T orders-db pg_dump -U pilot_admin -d orders -Fc > "$backup/orders.dump"
test -s "$backup/orders.dump"
printf 'Orders backup: %s\n' "$backup/orders.dump"
