-- PostgreSQL initialization script
-- Creates databases for Hive Metastore and application data

-- Create Hive Metastore database and user
CREATE DATABASE metastore_db;
CREATE USER metastore_user WITH PASSWORD 'metastore_pass';
GRANT ALL PRIVILEGES ON DATABASE metastore_db TO metastore_user;

-- Grant schema permissions (for PostgreSQL 15+)
\c metastore_db
GRANT ALL ON SCHEMA public TO metastore_user;
ALTER DATABASE metastore_db OWNER TO metastore_user;

-- Return to default database
\c postgres_admin

-- Enable extensions for application database
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create schemas for organization
CREATE SCHEMA IF NOT EXISTS master_data;
CREATE SCHEMA IF NOT EXISTS audit;

COMMENT ON SCHEMA master_data IS 'Product catalog, suppliers, and procurement rules';
COMMENT ON SCHEMA audit IS 'Audit logs and data quality reports';