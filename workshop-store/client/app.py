import os
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from flask import Flask, Response, request, send_from_directory

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024


@app.get('/')
def home():
    return send_from_directory(Path(__file__).parent, 'index.html')


@app.get('/health/live')
def live():
    return {'status': 'alive'}


@app.route('/api/<service>/<path:path>', methods=['GET', 'POST'])
def proxy(service, path):
    targets = {'catalog': os.environ['CATALOG_URL'], 'orders': os.environ['ORDERS_URL']}
    if service not in targets:
        return {'error': 'unknown service'}, 404
    # Fixed upstreams. No arbitrary URL proxying.
    url = targets[service] + '/' + path
    headers = {'Content-Type': 'application/json'}
    for name in ['Idempotency-Key', 'X-Request-ID']:
        if name in request.headers:
            headers[name] = request.headers[name]
    req = Request(url, data=request.get_data() if request.method == 'POST' else None,
                  headers=headers, method=request.method)
    try:
        with urlopen(req, timeout=5) as response:
            return Response(response.read(), status=response.status, content_type='application/json',
                            headers={'X-Request-ID': response.headers.get('X-Request-ID', '')})
    except HTTPError as exc:
        return Response(exc.read(), status=exc.code, content_type='application/json',
                        headers={'X-Request-ID': exc.headers.get('X-Request-ID', '')})
    except (URLError, TimeoutError):
        return {'error': 'service unavailable'}, 503
