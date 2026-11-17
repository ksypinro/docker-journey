CREATE ROLE catalog_app LOGIN PASSWORD 'catalog_dev';
ALTER DATABASE catalog OWNER TO catalog_app;
