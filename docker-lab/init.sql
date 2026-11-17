CREATE TABLE IF NOT EXISTS counters (
    id integer PRIMARY KEY CHECK (id = 1),
    visits bigint NOT NULL DEFAULT 0
);
INSERT INTO counters (id, visits) VALUES (1, 0) ON CONFLICT DO NOTHING;
