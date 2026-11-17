"""Shared transport plumbing. Domain code and databases remain separate."""
import json
import logging
import os
import re
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import psycopg
from psycopg.rows import dict_row
from flask import g, jsonify, request

logging.basicConfig(level=logging.INFO, format='%(message)s')


def database():
    return psycopg.connect(os.environ['DATABASE_URL'], row_factory=dict_row,
                           connect_timeout=3, options='-c statement_timeout=3000')


def upstream(url):
    try:
        req = Request(url, headers={'X-Request-ID': getattr(g, 'request_id', 'workshop')})
        with urlopen(req, timeout=2) as response:
            return json.load(response)
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        raise DependencyUnavailable() from exc


class DependencyUnavailable(Exception):
    pass


def configure(app, service):
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024

    @app.before_request
    def identify():
        candidate = request.headers.get('X-Request-ID', '')
        g.request_id = candidate if re.fullmatch(r'[A-Za-z0-9_-]{1,64}', candidate) else uuid.uuid4().hex

    @app.after_request
    def report(response):
        response.headers['X-Request-ID'] = g.request_id
        logging.info(json.dumps({'service': service, 'request_id': g.request_id,
                                 'method': request.method, 'path': request.path,
                                 'status': response.status_code}))
        return response

    @app.errorhandler(DependencyUnavailable)
    def unavailable(_):
        return jsonify(error='upstream unavailable', request_id=g.request_id), 503

    @app.errorhandler(psycopg.Error)
    def database_unavailable(_):
        return jsonify(error='database unavailable', request_id=g.request_id), 503

    @app.get('/health/live')
    def live():
        return {'service': service, 'status': 'alive'}

    @app.get('/health/ready')
    def ready():
        with database() as conn:
            conn.execute('SELECT 1')
        return {'service': service, 'status': 'ready'}
