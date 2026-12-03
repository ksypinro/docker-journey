"""Journey: a tiny web program for learning containers."""
import os
from datetime import datetime
from pathlib import Path

from flask import Flask

HERE = Path(__file__).parent
GREETING = HERE / "greeting.txt"
VISITS = HERE / "data" / "visits.log"
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8080"))

app = Flask(__name__)


@app.get("/")
def home():
    VISITS.parent.mkdir(exist_ok=True)
    with VISITS.open("a") as log:
        log.write(datetime.now().isoformat(timespec="seconds") + "\n")
    return GREETING.read_text()


if __name__ == "__main__":
    print(f"Journey is process {os.getpid()}, listening on {HOST}:{PORT}", flush=True)
    app.run(host=HOST, port=PORT, debug=False)
