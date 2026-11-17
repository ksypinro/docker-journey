CREATE TABLE IF NOT EXISTS orders (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    idempotency_key text NOT NULL UNIQUE,
    product_id integer NOT NULL,
    quantity integer NOT NULL CHECK (quantity BETWEEN 1 AND 20),
    unit_price_cents integer NOT NULL CHECK (unit_price_cents >= 0),
    created_at timestamptz NOT NULL DEFAULT now()
);
