"""Explicit, idempotent workshop bootstrap. Use versioned migrations for evolution."""
import os
from pathlib import Path
from services.common import database

name = os.environ['SERVICE']
if name not in {'catalog', 'orders'}:
    raise SystemExit('SERVICE must be catalog or orders')
with database() as conn:
    conn.execute((Path(__file__).resolve().parent.parent / 'sql' / f'{name}.sql').read_text())
print(f'{name}: schema ready')
