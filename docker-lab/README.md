# Docker Journey lab

Use the accompanying docker-tutorial.html for explanations. Run these commands
from this folder using macOS/Linux or a WSL shell. Install current Docker with
the Compose plugin and Buildx first. Ports are bound only to your own computer.

Create a LOCAL-ONLY lab secret (never use this example as a production secret):

```sh
mkdir -p secrets
printf '%s\n' 'local-demo-only-change-me' > secrets/db_password.txt
docker compose config --quiet
docker compose up --build --wait --wait-timeout 180
curl -fsS http://127.0.0.1:8080/
curl -fsS http://127.0.0.1:8080/readyz
curl -fsS -X POST http://127.0.0.1:8080/visits
docker compose down
```

The named database volume survives `down`. `docker compose down -v` deliberately
deletes this project's volume and all its database data. Do not use that command
until you intend to reset this disposable lab.

`POSTGRES_USER=journey` creates a superuser in the official image. This deliberately
small local lab reuses it in the web app. A deployed application must instead use
a separate non-superuser account and migrations run by a separate owner role.
The lab has no authentication, TLS, production secret store, or backup automation.

Python dependency versions are teaching pins, not a claim that these are the
latest or vulnerability-free releases. Base tags remain mutable. Transitive
dependencies are resolved at build time. A production build needs a reviewed
complete lock with hashes, digest-pinned base images and regular updates.

Postgres 17 is intentional: this volume path matches that major version. Review
the official image's data-directory and upgrade guidance before changing major
versions. Initialization SQL only runs when the data directory is empty.

Standalone local app: `python3 -m venv .venv`, activate it with
`. .venv/bin/activate`, `python -m pip install -r requirements.txt`, then
`python app.py`. Only `/`, `/healthz`, and `/readyz` work without Postgres.

Development override:
`docker compose -f compose.yaml -f compose.dev.yaml up --build --wait`.
Use the same `-f` flags for later lifecycle commands for that configuration.
