#!/bin/sh
# Stop only the native Catalog terminal first. Keep Orders, Client, and both native DBs.
set -eu
cd "$(dirname "$0")/.."
mode=${1:?Usage: one-container.sh desktop|linux}
case "$mode" in
 desktop)
  exec docker run --rm --name workshop-catalog -p 127.0.0.1:8001:8000 \
    -e DATABASE_URL=postgresql://catalog_app:catalog_dev@host.docker.internal:5433/catalog \
    -e ORDERS_URL=http://host.docker.internal:8002 workshop-store:basic;;
 linux)
  # Temporary host networking avoids exposing the native databases beyond loopback.
  exec docker run --rm --name workshop-catalog --network host \
    -e DATABASE_URL=postgresql://catalog_app:catalog_dev@127.0.0.1:5433/catalog \
    -e ORDERS_URL=http://127.0.0.1:8002 workshop-store:basic \
    gunicorn --bind 127.0.0.1:8001 services.catalog.app:app;;
 *) echo 'Use desktop for a local Docker Desktop context, linux for native rootful Linux.' >&2; exit 2;;
esac
