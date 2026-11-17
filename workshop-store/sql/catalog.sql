CREATE TABLE IF NOT EXISTS products (
    id integer PRIMARY KEY,
    name text NOT NULL,
    price_cents integer NOT NULL CHECK (price_cents >= 0)
);
INSERT INTO products (id,name,price_cents) VALUES
    (1,'Studio notebook',1800),(2,'Workshop mug',2400),(3,'Desk lamp',6900)
ON CONFLICT (id) DO NOTHING;
