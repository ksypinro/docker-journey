import os
import socket
from pathlib import Path

import psycopg
from flask import Flask, jsonify

app = Flask(__name__)


def connect():
    password_file = os.getenv("PGPASSWORD_FILE")
    password = Path(password_file).read_text().strip() if password_file else os.getenv("PGPASSWORD", "")
    return psycopg.connect(
        host=os.environ["PGHOST"], port=int(os.getenv("PGPORT", "5432")),
        dbname=os.getenv("PGDATABASE", "journey"), user=os.getenv("PGUSER", "journey"),
        password=password, connect_timeout=3, options="-c statement_timeout=3000",
    )


@app.get("/")
def index():
    return jsonify(message="Hello from the Docker journey", hostname=socket.gethostname())


@app.get("/healthz")
def health():
    return jsonify(status="alive")


@app.get("/readyz")
def ready():
    if "PGHOST" not in os.environ:
        return jsonify(status="ready", mode="standalone")
    try:
        with connect() as conn:
            row = conn.execute("SELECT visits FROM counters WHERE id = 1").fetchone()
        if row is None:
            return jsonify(status="not_ready"), 503
        return jsonify(status="ready", mode="database")
    except (psycopg.Error, OSError):
        app.logger.warning("Database readiness check failed")
        return jsonify(status="not_ready"), 503


@app.post("/visits")
def visits():
    if "PGHOST" not in os.environ:
        return jsonify(error="Database is not configured; use the Compose lab"), 503
    try:
        with connect() as conn:
            row = conn.execute(
                "UPDATE counters SET visits = visits + 1 WHERE id = 1 RETURNING visits"
            ).fetchone()
        if row is None:
            return jsonify(error="Counter is not initialized"), 503
        return jsonify(visits=row[0], hostname=socket.gethostname())
    except (psycopg.Error, OSError):
        app.logger.warning("Database operation failed")
        return jsonify(error="Database temporarily unavailable"), 503


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8080)
