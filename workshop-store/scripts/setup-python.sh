#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
for role in catalog orders client; do
  python3 -m venv ".venv-$role"
  ".venv-$role/bin/python" -m pip install -r requirements.txt
done
