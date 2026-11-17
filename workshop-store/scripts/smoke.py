"""Live, end-to-end contract check. Requires an already running pilot."""
import json
import os
import uuid
from urllib.request import Request, urlopen
from urllib.error import HTTPError

base = os.environ.get('PILOT_URL', 'http://127.0.0.1:3000')

def call(path, body=None, key=None):
    headers = {'Content-Type': 'application/json', 'X-Request-ID': 'workshop-smoke'}
    if key:
        headers['Idempotency-Key'] = key
    req = Request(base + '/api/' + path,
                  data=None if body is None else json.dumps(body).encode(), headers=headers)
    try:
        with urlopen(req, timeout=8) as r:
            return r.status, json.load(r)
    except HTTPError as r:
        return r.code, json.load(r)

status, products = call('catalog/products')
assert status == 200 and products, (status, products)
product_id = products[0]['id']
key = str(uuid.uuid4())
body = {'product_id': product_id, 'quantity': 1}
status, first = call('orders/orders', body, key)
assert status == 201, (status, first)
status, repeated = call('orders/orders', body, key)
assert status == 200 and repeated['id'] == first['id'], (status, repeated)
status, conflict = call('orders/orders', {'product_id': product_id, 'quantity': 2}, key)
assert status == 409, (status, conflict)
status, summary = call(f'catalog/products/{product_id}/activity')
assert status == 200 and summary['order_count'] >= 1, (status, summary)
print(json.dumps({'result': 'PASS', 'order_id': first['id'], 'idempotent_replay': True,
                  'conflicting_replay_rejected': True, 'reverse_service_call': True}, indent=2))
