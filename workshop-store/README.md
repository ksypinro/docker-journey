# Workshop Store: the Docker journey pilot

Browser client + Catalog API + Orders API + two PostgreSQL 17 instances. Orders reads Catalog prices. Catalog's activity endpoint reads Orders summaries. No service reads the other service's database. One shared image keeps the workshop build small; independent images/releases are a later exercise.

This is a local teaching application. It has no authentication, payments, stock reservation, distributed transaction, or production availability guarantee. Development credentials are intentionally visible and must never be reused outside this pilot. Container databases bootstrap separate non-superuser application roles, but the application roles own their databases for this workshop. Separate migration and runtime grants are a production exercise.

## Prerequisites

Use macOS or Linux, or a Linux distribution under WSL2. Install Python 3.12, PostgreSQL 17 client/server tools, and Docker Engine with Compose v2 or Docker Desktop before the workshop. Put `python3`, `initdb`, `pg_ctl`, `psql`, `createdb`, `pg_dump` on PATH. On Homebrew systems PostgreSQL binaries can require an explicit PATH entry. Native Windows is outside the shell/Gunicorn path used here. Use a local Docker context, not a remote Engine. Reserve ports 3000, 8001, 8002, 5433, 5434. Run from this project directory and never as OS root.

The deck and notes work offline. First dependency installation and Docker pulls require internet. Dependencies pin direct Python requirements and use major/minor image tags for teaching; neither is a complete production reproducibility lock. PostgreSQL 17 is intentional: these volume paths must not be copied unchanged into a different major version.

## Phase 0: entirely native local development

No Docker command is involved.

```sh
sh scripts/setup-python.sh
sh scripts/native-db.sh start
sh scripts/migrate-local.sh
```

Open three terminals in this directory:

```sh
sh scripts/local-service.sh catalog
sh scripts/local-service.sh orders
sh scripts/local-service.sh client
```

Run one command in each terminal. Visit http://127.0.0.1:3000. In a fourth terminal run `python3 scripts/smoke.py`. It must report PASS, the same order ID on replay, 409 for a conflicting payload, and a working reverse service call. Buy one and choose Activity in the browser. The browser uses same-origin `/api` routes on the client server, which proxies to the services. It never tries to resolve Docker service names.

Local PostgreSQL state lives in `.state/catalog` and `.state/orders`. The two separate instances listen only on loopback, on 5433 and 5434. Private socket directories use local trust for workshop administration; TCP uses SCRAM passwords. Application virtual environments separate Python packages, not kernels, ports, or operating-system libraries.

## Phase 1: one service in a container

Stop only native Catalog using Ctrl-C in its terminal. Keep native Orders, Client, and both databases running.

```sh
docker build -f Dockerfile.basic -t workshop-store:basic .
sh scripts/one-container.sh desktop
```

On native rootful Linux use `sh scripts/one-container.sh linux` instead. Desktop uses `host.docker.internal` to reach native loopback services. The Linux variant temporarily shares host networking so native PostgreSQL stays loopback-only. This is an explicit teaching exception, not the final bridge design. Rootless users should perform this hybrid phase on Desktop or a dedicated native rootful lab host, or proceed to Phase 2 after studying the boundary. Run smoke again. Stop the foreground container using Ctrl-C when finished.

## Phase 2: move the two databases, preserve the data

Stop all three native web processes. Leave native databases running for export. Quiescing the pilot makes the two sequential dumps represent a stable application dataset.

```sh
sh scripts/export-native.sh
sh scripts/native-db.sh stop
docker compose -f compose.yaml -f compose.db.yaml up -d --wait catalog-db orders-db
```

Use the actual absolute directory printed by export-native.sh:

```sh
sh scripts/restore-to-containers.sh /absolute/path/to/native-export.XXXXXX
```

The restore refuses nonempty destinations. If this is a fresh database-only exercise with no native data to preserve, use `sh scripts/migrate-local.sh` after the database containers are healthy instead. Do not run both paths on the same destination without understanding the state. Start the three native services again and run smoke. Their loopback database ports remain 5433 and 5434. Each database container listens internally on 5432.

## Phase 3: all services in Compose

Stop all native web processes. Keep the imported volumes. Remove the temporary database publications by removing the Phase 2 containers and networks while retaining volumes:

```sh
docker compose -f compose.yaml -f compose.db.yaml down
docker compose up -d --build --wait
python3 scripts/smoke.py
```

Do not add `-v`. Compose's base configuration publishes only the client at 127.0.0.1:3000. App services use `catalog:8000` and `orders:8000`. Each service joins the app network and only its own database network. Databases join separate internal networks. Migration jobs finish before their corresponding API starts. Health checks test each API's own database; they do not recursively check each other. A successful healthcheck is not an automatic recovery controller for subsequent failures.

## Phase 4: observe and break deliberately

```sh
docker compose ps
docker compose logs --tail 30 catalog orders
docker compose stop catalog
```

New Orders requests needing a product price fail with 503. Existing-order replay and Orders listing can still succeed without Catalog. Restart with `docker compose start catalog`. Then stop only `orders-db`: Catalog's product listing should still work, but order writes and Catalog activity fail. Restart the database and verify recovery. No automatic background retry creates an order. Browser retries retain their key while the page stays open; reloading the page loses its in-memory pending keys.

```sh
docker compose up -d --no-deps --force-recreate orders
python3 scripts/smoke.py
sh scripts/backup-orders.sh
sh scripts/verify-restore.sh /absolute/path/to/backups/orders.XXXXXX/orders.dump
```

Compare the original saved order ID before and after replacement. Smoke creates an additional order, so it alone does not prove preservation of the original. The restore script creates a fresh database in the same instance and leaves it for inspection. It checks archive usability, not host-loss recovery. A production drill must restore independently and verify application behavior, ownership, completeness, and recovery time.

For a source-edit demonstration:

```sh
docker compose -f compose.yaml -f compose.dev.yaml up -d catalog
```

The read-only source bind mount plus Gunicorn reload is a development tool. Return to the base configuration with `docker compose up -d --build catalog`.

## Cleanup

`docker compose down` removes the pilot containers and networks and retains named volumes. `sh scripts/native-db.sh stop` stops retained native clusters. No script deletes the native data, backups, or named volumes automatically. A deliberate `docker compose down -v` deletes this project's named volume data. Review the active project/context and recoverable backups before choosing that deletion.

## Scope and teaching limits

The idempotency key has a database uniqueness constraint and rejects changed payloads. It prevents duplicate order rows for that key in this database; it does not implement an atomic distributed transaction, payment safety, or exactly-once delivery. Product deletion or an invalid product currently appears as dependency unavailability to Orders. Runtime credentials need secret delivery and rotation outside a local workshop. Readiness checks query the database but do not verify all schema invariants. The schema script bootstraps idempotently; it is not a versioned migration framework. Two Gunicorn workers and an Orders-to-Catalog two-second timeout illustrate bounded work, not a measured production capacity recommendation.

For further learning, read the generated HTML deck and presenter notes. Keep the participant app and slide filenames separate: the app runs at localhost:3000; the presentation opens as an HTML file.
