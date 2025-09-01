-- Database initialization script for VKarma
-- This script sets up the initial database structure and extensions

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable pgcrypto for password hashing
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Enable full text search
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create application user (if not exists)
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'vkarma') THEN
        CREATE ROLE vkarma WITH LOGIN PASSWORD 'vkarma123';
    END IF;
END
$$;

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE vkarma TO vkarma;
GRANT ALL ON SCHEMA public TO vkarma;

-- Set timezone
SET timezone = 'UTC';

-- Create initial indexes for better performance
-- These will be supplemented by Alembic migrations

-- Full text search indexes (will be created by migrations)
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_projects_search 
--   ON projects USING gin(to_tsvector('english', title || ' ' || COALESCE(description, '')));

-- Performance indexes (will be created by migrations)
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_decks_updated_at ON decks(updated_at DESC);
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_jobs_status_created ON jobs(status, created_at);

-- Insert initial data will be handled by seed scripts

COMMIT;