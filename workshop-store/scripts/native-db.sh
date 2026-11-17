#!/bin/sh
# Native PostgreSQL 17 tools must already be on PATH. No Docker in this phase.
set -eu
cd "$(dirname "$0")/.."
ROOT=$(pwd)
ACTION=${1:-start}
pwfile=''
trap '[ -z "$pwfile" ] || rm -f "$pwfile"' EXIT
case "$ACTION" in start|stop) ;; *) echo 'Usage: native-db.sh start|stop' >&2; exit 2;; esac
for role in catalog orders; do
  case "$role" in catalog) port=5433;; orders) port=5434;; esac
  data="$ROOT/.state/$role"
  sock="$ROOT/.state/socket-$role"
  if [ "$ACTION" = stop ]; then
    if [ -f "$data/postmaster.pid" ]; then pg_ctl -D "$data" -m fast -w stop; fi
    continue
  fi
  mkdir -p "$sock"
  chmod 700 "$sock"
  if [ ! -f "$data/PG_VERSION" ]; then
    pwfile=$(mktemp "$ROOT/.state/init-password.XXXXXX")
    printf '%s\n' admin_dev > "$pwfile"
    initdb -D "$data" --username=pilot_admin --auth-local=trust --auth-host=scram-sha-256 --pwfile="$pwfile"
    rm -f "$pwfile"
    pwfile=''
  fi
  if [ ! -f "$data/postmaster.pid" ]; then
    pg_ctl -D "$data" -l "$ROOT/.state/$role.log" \
      -o "-p $port -h 127.0.0.1 -k '$sock'" -w start
  fi
  if [ "$(psql -h "$sock" -p "$port" -U pilot_admin -d postgres -Atc "SELECT count(*) FROM pg_roles WHERE rolname='${role}_app'")" = 0 ]; then
    psql -v ON_ERROR_STOP=1 -h "$sock" -p "$port" -U pilot_admin -d postgres \
      -c "CREATE ROLE ${role}_app LOGIN PASSWORD '${role}_dev'"
  fi
  if [ "$(psql -h "$sock" -p "$port" -U pilot_admin -d postgres -Atc "SELECT count(*) FROM pg_database WHERE datname='$role'")" = 0 ]; then
    createdb -h "$sock" -p "$port" -U pilot_admin -O "${role}_app" "$role"
  fi
done
