-- Initial setup for vkarma database
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create initial schemas
CREATE SCHEMA IF NOT EXISTS public;

-- Set default permissions
GRANT ALL ON SCHEMA public TO vkarma;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO vkarma;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO vkarma;

-- Create some initial indexes for full text search
CREATE INDEX IF NOT EXISTS idx_trgm_search ON pg_trgm_ops;