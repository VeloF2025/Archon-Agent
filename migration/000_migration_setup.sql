-- Migration Setup
-- Creates migration tracking table if it doesn't exist

BEGIN;

-- Create migration_log table to track applied migrations
CREATE TABLE IF NOT EXISTS migration_log (
    version VARCHAR(10) PRIMARY KEY,
    description TEXT NOT NULL,
    applied_at TIMESTAMPTZ DEFAULT NOW(),
    applied_by VARCHAR(100) DEFAULT current_user
);

-- Add index
CREATE INDEX IF NOT EXISTS idx_migration_log_applied_at ON migration_log(applied_at);

-- Add comment
COMMENT ON TABLE migration_log IS 'Tracks applied database migrations for version control';

COMMIT;

-- Success message
DO $$ 
BEGIN 
    RAISE NOTICE '✅ Migration tracking system initialized!';
END $$;