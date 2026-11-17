#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
SERVICE=catalog DATABASE_URL=postgresql://catalog_app:catalog_dev@127.0.0.1:5433/catalog \
  .venv-catalog/bin/python -m services.migrate
SERVICE=orders DATABASE_URL=postgresql://orders_app:orders_dev@127.0.0.1:5434/orders \
  .venv-orders/bin/python -m services.migrate
