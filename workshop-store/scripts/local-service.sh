#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
role=${1:?Usage: local-service.sh catalog|orders|client}
case "$role" in
  catalog)
    export DATABASE_URL=${DATABASE_URL:-postgresql://catalog_app:catalog_dev@127.0.0.1:5433/catalog}
    export ORDERS_URL=${ORDERS_URL:-http://127.0.0.1:8002}
    port=8001; module=services.catalog.app:app;;
  orders)
    export DATABASE_URL=${DATABASE_URL:-postgresql://orders_app:orders_dev@127.0.0.1:5434/orders}
    export CATALOG_URL=${CATALOG_URL:-http://127.0.0.1:8001}
    port=8002; module=services.orders.app:app;;
  client)
    export CATALOG_URL=${CATALOG_URL:-http://127.0.0.1:8001}
    export ORDERS_URL=${ORDERS_URL:-http://127.0.0.1:8002}
    port=3000; module=client.app:app;;
  *) echo 'Unknown service' >&2; exit 2;;
esac
exec ".venv-$role/bin/gunicorn" --bind "127.0.0.1:$port" --workers 2 --access-logfile - "$module"
