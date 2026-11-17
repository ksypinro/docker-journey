import os
import re
from flask import Flask, jsonify, request
from services.common import configure, database, upstream

app = Flask(__name__)
configure(app, 'orders')


def same_payload(row, product_id, quantity):
    return row['product_id'] == product_id and row['quantity'] == quantity


@app.post('/orders')
def create_order():
    body = request.get_json(silent=True) or {}
    if not isinstance(body, dict):
        return jsonify(error='JSON object required'), 400
    product_id, quantity = body.get('product_id'), body.get('quantity')
    key = request.headers.get('Idempotency-Key', '')
    if type(product_id) is not int or product_id < 1 or type(quantity) is not int or not 1 <= quantity <= 20:
        return jsonify(error='positive product_id and quantity 1..20 required'), 400
    if not re.fullmatch(r'[A-Za-z0-9_-]{8,80}', key):
        return jsonify(error='Idempotency-Key must contain 8..80 letters, digits, underscores or hyphens'), 400
    with database() as conn:
        old = conn.execute('SELECT * FROM orders WHERE idempotency_key=%s', (key,)).fetchone()
    if old:
        return (jsonify(old), 200) if same_payload(old, product_id, quantity) else (jsonify(error='key reused with different payload'), 409)
    # Fetch price outside the DB transaction. No inventory reservation in this pilot.
    product = upstream(f"{os.environ['CATALOG_URL']}/products/{product_id}")
    with database() as conn:
        row = conn.execute('''INSERT INTO orders
            (idempotency_key,product_id,quantity,unit_price_cents)
            VALUES (%s,%s,%s,%s) ON CONFLICT (idempotency_key) DO NOTHING RETURNING *''',
            (key, product_id, quantity, product['price_cents'])).fetchone()
        created = row is not None
        if row is None:
            row = conn.execute('SELECT * FROM orders WHERE idempotency_key=%s', (key,)).fetchone()
        if not same_payload(row, product_id, quantity):
            return jsonify(error='key reused with different payload'), 409
    return jsonify(row), 201 if created else 200


@app.get('/orders')
def orders():
    with database() as conn:
        return jsonify(conn.execute('SELECT * FROM orders ORDER BY id DESC LIMIT 50').fetchall())


@app.get('/summary/<int:product_id>')
def summary(product_id):
    with database() as conn:
        row = conn.execute('''SELECT COUNT(*) AS order_count, COALESCE(SUM(quantity),0) AS units
                              FROM orders WHERE product_id=%s''', (product_id,)).fetchone()
    return jsonify(product_id=product_id, **row)
