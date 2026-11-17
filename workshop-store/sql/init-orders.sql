CREATE ROLE orders_app LOGIN PASSWORD 'orders_dev';
ALTER DATABASE orders OWNER TO orders_app;
