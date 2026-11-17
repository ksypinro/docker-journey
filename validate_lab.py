"""Application contract checks; these do not replace a live PostgreSQL integration test."""
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent / 'docker-lab'))
import app as module


def main():
    client = module.app.test_client()
    checks = 0
    with patch.dict(os.environ, {}, clear=True):
        assert client.get('/').json['message'] == 'Hello from the Docker journey'; checks += 1
        assert client.get('/healthz').status_code == 200; checks += 1
        assert client.get('/readyz').json['mode'] == 'standalone'; checks += 1
        assert client.post('/visits').status_code == 503; checks += 1
        assert client.get('/visits').status_code == 405; checks += 1
    with patch.dict(os.environ, {'PGHOST': 'db'}, clear=True):
        with patch.object(module, 'connect', side_effect=module.psycopg.OperationalError('unavailable')):
            assert client.get('/healthz').status_code == 200; checks += 1
            assert client.get('/readyz').status_code == 503; checks += 1
            assert client.post('/visits').status_code == 503; checks += 1
        conn = MagicMock()
        conn.__enter__.return_value = conn
        conn.execute.return_value.fetchone.return_value = (7,)
        with patch.object(module, 'connect', return_value=conn):
            assert client.get('/readyz').json == {'status': 'ready', 'mode': 'database'}; checks += 1
            assert client.post('/visits').json['visits'] == 7; checks += 1
            assert 'UPDATE counters SET visits = visits + 1' in conn.execute.call_args[0][0]; checks += 1
            conn.execute.return_value.fetchone.return_value = None
            assert client.get('/readyz').status_code == 503; checks += 1
            assert client.post('/visits').status_code == 503; checks += 1
    print(f'{checks} application assertions passed. Database success/failure paths used test doubles; no live database integration was performed.')


if __name__ == '__main__':
    main()
