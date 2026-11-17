import os
from flask import Flask, jsonify
from services.common import configure, database, upstream

app = Flask(__name__)
configure(app, 'catalog')


@app.get('/products')
def products():
    with database() as conn:
        return jsonify(conn.execute('SELECT id,name,price_cents FROM products ORDER BY id').fetchall())


@app.get('/products/<int:product_id>')
def product(product_id):
    with database() as conn:
        row = conn.execute('SELECT id,name,price_cents FROM products WHERE id=%s', (product_id,)).fetchone()
    return (jsonify(row), 200) if row else (jsonify(error='product not found'), 404)


@app.get('/products/<int:product_id>/activity')
def activity(product_id):
    # Reverse-direction call. Orders' summary endpoint never calls Catalog.
    return jsonify(upstream(f"{os.environ['ORDERS_URL']}/summary/{product_id}"))
