-- ARCHON AGENT MEMORY SYSTEM MIGRATION
-- Execute this entire script in your Supabase SQL Editor
-- This creates all necessary tables for the agent memory system

-- =============================================================================
-- MIGRATION SETUP (000_migration_setup.sql)
-- =============================================================================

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

-- =============================================================================
-- AGENT MEMORY SYSTEM (001_agent_memory_system.sql)
-- =============================================================================

-- Begin transaction
BEGIN;

-- Create agent_memories table
CREATE TABLE IF NOT EXISTS agent_memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_name VARCHAR(100) NOT NULL,
    memory_type VARCHAR(50) NOT NULL CHECK (memory_type IN ('conversation', 'learning', 'context', 'preference')),
    content TEXT NOT NULL,
    metadata JSONB DEFAULT '{}',
    user_id VARCHAR(255),
    project_id VARCHAR(255), -- Using VARCHAR to match existing project IDs
    tags TEXT[] DEFAULT ARRAY[]::TEXT[],
    importance INTEGER DEFAULT 5 CHECK (importance >= 1 AND importance <= 10),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ,
    
    -- Add constraint names for better management
    CONSTRAINT agent_memories_importance_range CHECK (importance >= 1 AND importance <= 10),
    CONSTRAINT agent_memories_memory_type_valid CHECK (memory_type IN ('conversation', 'learning', 'context', 'preference'))
);

-- Create agent_findings table
CREATE TABLE IF NOT EXISTS agent_findings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_name VARCHAR(100) NOT NULL,
    finding_type VARCHAR(50) NOT NULL CHECK (finding_type IN ('insight', 'pattern', 'recommendation', 'warning')),
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    confidence DECIMAL(5,4) DEFAULT 0.5000 CHECK (confidence >= 0.0000 AND confidence <= 1.0000),
    evidence JSONB DEFAULT '{}',
    project_id VARCHAR(255),
    user_id VARCHAR(255),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Add constraint names for better management
    CONSTRAINT agent_findings_confidence_range CHECK (confidence >= 0.0000 AND confidence <= 1.0000),
    CONSTRAINT agent_findings_finding_type_valid CHECK (finding_type IN ('insight', 'pattern', 'recommendation', 'warning'))
);

-- Create agent_checkpoints table for workflow state persistence
CREATE TABLE IF NOT EXISTS agent_checkpoints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_name VARCHAR(100) NOT NULL,
    workflow_id VARCHAR(255) NOT NULL,
    checkpoint_name VARCHAR(100) NOT NULL,
    state_data JSONB NOT NULL DEFAULT '{}',
    project_id VARCHAR(255),
    user_id VARCHAR(255),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Unique constraint for workflow checkpoints
    CONSTRAINT unique_agent_workflow_checkpoint UNIQUE(agent_name, workflow_id, checkpoint_name)
);

-- Create query_routes table for routing optimization
CREATE TABLE IF NOT EXISTS query_routes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    query_hash VARCHAR(64) NOT NULL UNIQUE,
    query_text TEXT NOT NULL,
    route_decision VARCHAR(50) NOT NULL CHECK (route_decision IN ('vector', 'keyword', 'hybrid', 'cached')),
    performance_score DECIMAL(5,4) DEFAULT 0.5000 CHECK (performance_score >= 0.0000 AND performance_score <= 1.0000),
    execution_time_ms INTEGER,
    result_quality_score DECIMAL(5,4),
    agent_name VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Add constraint names
    CONSTRAINT query_routes_performance_range CHECK (performance_score >= 0.0000 AND performance_score <= 1.0000),
    CONSTRAINT query_routes_quality_range CHECK (result_quality_score >= 0.0000 AND result_quality_score <= 1.0000),
    CONSTRAINT query_routes_route_valid CHECK (route_decision IN ('vector', 'keyword', 'hybrid', 'cached'))
);

-- Create hallucination_checks table for AI output validation
CREATE TABLE IF NOT EXISTS hallucination_checks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_name VARCHAR(100) NOT NULL,
    query_text TEXT NOT NULL,
    response_text TEXT NOT NULL,
    validation_result VARCHAR(20) NOT NULL CHECK (validation_result IN ('valid', 'hallucination', 'uncertain')),
    confidence_score DECIMAL(5,4) DEFAULT 0.5000 CHECK (confidence_score >= 0.0000 AND confidence_score <= 1.0000),
    validation_method VARCHAR(50) CHECK (validation_method IN ('cross_reference', 'fact_check', 'consistency')),
    evidence JSONB DEFAULT '{}',
    user_id VARCHAR(255),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Add constraint names
    CONSTRAINT hallucination_checks_confidence_range CHECK (confidence_score >= 0.0000 AND confidence_score <= 1.0000),
    CONSTRAINT hallucination_checks_result_valid CHECK (validation_result IN ('valid', 'hallucination', 'uncertain')),
    CONSTRAINT hallucination_checks_method_valid CHECK (validation_method IN ('cross_reference', 'fact_check', 'consistency'))
);

-- Create indexes for performance

-- agent_memories indexes
CREATE INDEX IF NOT EXISTS idx_agent_memories_agent_name ON agent_memories(agent_name);
CREATE INDEX IF NOT EXISTS idx_agent_memories_memory_type ON agent_memories(memory_type);
CREATE INDEX IF NOT EXISTS idx_agent_memories_user_id ON agent_memories(user_id);
CREATE INDEX IF NOT EXISTS idx_agent_memories_project_id ON agent_memories(project_id);
CREATE INDEX IF NOT EXISTS idx_agent_memories_importance ON agent_memories(importance DESC);
CREATE INDEX IF NOT EXISTS idx_agent_memories_created_at ON agent_memories(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_agent_memories_expires_at ON agent_memories(expires_at) WHERE expires_at IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_agent_memories_tags ON agent_memories USING GIN(tags);
CREATE INDEX IF NOT EXISTS idx_agent_memories_agent_user ON agent_memories(agent_name, user_id);
CREATE INDEX IF NOT EXISTS idx_agent_memories_agent_project ON agent_memories(agent_name, project_id);

-- agent_findings indexes
CREATE INDEX IF NOT EXISTS idx_agent_findings_agent_name ON agent_findings(agent_name);
CREATE INDEX IF NOT EXISTS idx_agent_findings_finding_type ON agent_findings(finding_type);
CREATE INDEX IF NOT EXISTS idx_agent_findings_user_id ON agent_findings(user_id);
CREATE INDEX IF NOT EXISTS idx_agent_findings_project_id ON agent_findings(project_id);
CREATE INDEX IF NOT EXISTS idx_agent_findings_confidence ON agent_findings(confidence DESC);
CREATE INDEX IF NOT EXISTS idx_agent_findings_created_at ON agent_findings(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_agent_findings_agent_user ON agent_findings(agent_name, user_id);
CREATE INDEX IF NOT EXISTS idx_agent_findings_agent_project ON agent_findings(agent_name, project_id);

-- agent_checkpoints indexes
CREATE INDEX IF NOT EXISTS idx_agent_checkpoints_agent_workflow ON agent_checkpoints(agent_name, workflow_id);
CREATE INDEX IF NOT EXISTS idx_agent_checkpoints_project_id ON agent_checkpoints(project_id);
CREATE INDEX IF NOT EXISTS idx_agent_checkpoints_created_at ON agent_checkpoints(created_at DESC);

-- query_routes indexes
CREATE INDEX IF NOT EXISTS idx_query_routes_hash ON query_routes(query_hash);
CREATE INDEX IF NOT EXISTS idx_query_routes_agent ON query_routes(agent_name);
CREATE INDEX IF NOT EXISTS idx_query_routes_performance ON query_routes(performance_score DESC);
CREATE INDEX IF NOT EXISTS idx_query_routes_created_at ON query_routes(created_at DESC);

-- hallucination_checks indexes
CREATE INDEX IF NOT EXISTS idx_hallucination_checks_agent ON hallucination_checks(agent_name);
CREATE INDEX IF NOT EXISTS idx_hallucination_checks_result ON hallucination_checks(validation_result);
CREATE INDEX IF NOT EXISTS idx_hallucination_checks_confidence ON hallucination_checks(confidence_score DESC);
CREATE INDEX IF NOT EXISTS idx_hallucination_checks_created_at ON hallucination_checks(created_at DESC);

-- Full-text search indexes
CREATE INDEX IF NOT EXISTS idx_agent_memories_content_fts ON agent_memories USING GIN(to_tsvector('english', content));
CREATE INDEX IF NOT EXISTS idx_agent_findings_description_fts ON agent_findings USING GIN(to_tsvector('english', description));

-- Create function for updating timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language plpgsql;

-- Create triggers for updated_at columns
DROP TRIGGER IF EXISTS update_agent_memories_updated_at ON agent_memories;
CREATE TRIGGER update_agent_memories_updated_at
    BEFORE UPDATE ON agent_memories
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_agent_findings_updated_at ON agent_findings;
CREATE TRIGGER update_agent_findings_updated_at
    BEFORE UPDATE ON agent_findings
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_agent_checkpoints_updated_at ON agent_checkpoints;
CREATE TRIGGER update_agent_checkpoints_updated_at
    BEFORE UPDATE ON agent_checkpoints
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Add comments for documentation
COMMENT ON TABLE agent_memories IS 'Long-term memory storage for AI agents with support for different memory types and expiration';
COMMENT ON TABLE agent_findings IS 'Insights, patterns, and recommendations discovered by AI agents during operation';
COMMENT ON TABLE agent_checkpoints IS 'Workflow state persistence for complex agent orchestration and resume capability';
COMMENT ON TABLE query_routes IS 'Query routing optimization data to improve search performance over time';
COMMENT ON TABLE hallucination_checks IS 'AI output validation and fact-checking results to maintain quality';

-- Column comments
COMMENT ON COLUMN agent_memories.memory_type IS 'Type of memory: conversation, learning, context, preference';
COMMENT ON COLUMN agent_memories.importance IS 'Importance score 1-10 for memory prioritization and cleanup';
COMMENT ON COLUMN agent_memories.expires_at IS 'Optional expiration timestamp for temporary memories';
COMMENT ON COLUMN agent_findings.confidence IS 'Confidence score 0.0-1.0 for finding reliability';
COMMENT ON COLUMN agent_findings.finding_type IS 'Type of finding: insight, pattern, recommendation, warning';
COMMENT ON COLUMN agent_checkpoints.state_data IS 'JSON state data for workflow continuation';
COMMENT ON COLUMN query_routes.query_hash IS 'SHA-256 hash of query for deduplication';
COMMENT ON COLUMN hallucination_checks.validation_result IS 'Result: valid, hallucination, uncertain';

-- Create sample view for agent memory summary
CREATE OR REPLACE VIEW agent_memory_summary AS
SELECT 
    agent_name,
    memory_type,
    COUNT(*) as memory_count,
    AVG(importance) as avg_importance,
    MAX(created_at) as latest_memory,
    MIN(created_at) as earliest_memory,
    COUNT(CASE WHEN expires_at IS NOT NULL AND expires_at > NOW() THEN 1 END) as expiring_memories
FROM agent_memories 
WHERE (expires_at IS NULL OR expires_at > NOW())
GROUP BY agent_name, memory_type
ORDER BY agent_name, memory_type;

COMMENT ON VIEW agent_memory_summary IS 'Summary statistics for agent memories by type and agent';

-- Create view for high-confidence findings
CREATE OR REPLACE VIEW high_confidence_findings AS
SELECT 
    agent_name,
    finding_type,
    title,
    description,
    confidence,
    project_id,
    created_at
FROM agent_findings 
WHERE confidence > 0.8
ORDER BY confidence DESC, created_at DESC;

COMMENT ON VIEW high_confidence_findings IS 'High-confidence findings (>0.8) for quick insights';

-- Insert migration record
INSERT INTO migration_log (version, description, applied_at) 
VALUES ('001', 'Agent Memory System - Core tables for agent memory, findings, and workflow persistence', NOW())
ON CONFLICT (version) DO NOTHING;

-- Commit transaction
COMMIT;

-- Success message
DO $$ 
BEGIN 
    RAISE NOTICE '✅ Migration 001 completed successfully!';
    RAISE NOTICE '📊 Created tables: agent_memories, agent_findings, agent_checkpoints, query_routes, hallucination_checks';
    RAISE NOTICE '🔍 Created indexes for optimal query performance';
    RAISE NOTICE '⚡ Created triggers for automatic timestamp updates';
    RAISE NOTICE '📈 Created views for memory and findings analytics';
    RAISE NOTICE '🚀 Agent memory system is ready for use!';
END $$;

-- =============================================================================
-- VERIFICATION SCRIPT
-- =============================================================================

-- Check that all tables were created successfully
DO $$
DECLARE
    table_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO table_count 
    FROM information_schema.tables 
    WHERE table_schema = 'public' 
    AND table_name IN (
        'migration_log', 
        'agent_memories', 
        'agent_findings', 
        'agent_checkpoints', 
        'query_routes', 
        'hallucination_checks'
    );
    
    RAISE NOTICE '✅ Successfully created % agent memory tables', table_count;
    
    IF table_count = 6 THEN
        RAISE NOTICE '🎉 All agent memory system tables created successfully!';
        RAISE NOTICE '📋 Tables: migration_log, agent_memories, agent_findings, agent_checkpoints, query_routes, hallucination_checks';
        RAISE NOTICE '🔧 Views: agent_memory_summary, high_confidence_findings';
        RAISE NOTICE '⚡ Triggers: Auto-update timestamps on all tables';
        RAISE NOTICE '🔍 Indexes: Performance-optimized indexes created';
    ELSE
        RAISE WARNING '⚠️ Expected 6 tables but found %. Please check for errors.', table_count;
    END IF;
END $$;