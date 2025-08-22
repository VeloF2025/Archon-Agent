-- Agent Memory System Tables
-- Creates tables for agent long-term memory and findings

-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Agent Memories Table
CREATE TABLE IF NOT EXISTS agent_memories (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_name VARCHAR(100) NOT NULL,
    memory_type VARCHAR(50) NOT NULL, -- 'conversation', 'learning', 'context', 'preference'
    content TEXT NOT NULL,
    metadata JSONB DEFAULT '{}',
    user_id VARCHAR(255),
    project_id UUID,
    tags TEXT[] DEFAULT '{}',
    importance INTEGER DEFAULT 5 CHECK (importance >= 1 AND importance <= 10),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ,
    
    -- Indexes for performance
    CONSTRAINT agent_memories_agent_name_idx FOREIGN KEY (project_id) REFERENCES archon_projects(id) ON DELETE CASCADE
);

-- Indexes for agent_memories
CREATE INDEX IF NOT EXISTS idx_agent_memories_agent_name ON agent_memories(agent_name);
CREATE INDEX IF NOT EXISTS idx_agent_memories_memory_type ON agent_memories(memory_type);
CREATE INDEX IF NOT EXISTS idx_agent_memories_user_id ON agent_memories(user_id);
CREATE INDEX IF NOT EXISTS idx_agent_memories_project_id ON agent_memories(project_id);
CREATE INDEX IF NOT EXISTS idx_agent_memories_importance ON agent_memories(importance);
CREATE INDEX IF NOT EXISTS idx_agent_memories_created_at ON agent_memories(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_agent_memories_expires_at ON agent_memories(expires_at) WHERE expires_at IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_agent_memories_tags ON agent_memories USING GIN(tags);

-- Agent Findings Table
CREATE TABLE IF NOT EXISTS agent_findings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_name VARCHAR(100) NOT NULL,
    finding_type VARCHAR(50) NOT NULL, -- 'insight', 'pattern', 'recommendation', 'warning'
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    confidence NUMERIC(3,2) DEFAULT 0.5 CHECK (confidence >= 0.0 AND confidence <= 1.0),
    evidence JSONB DEFAULT '{}',
    project_id UUID,
    user_id VARCHAR(255),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Foreign key constraint
    CONSTRAINT agent_findings_project_fk FOREIGN KEY (project_id) REFERENCES archon_projects(id) ON DELETE CASCADE
);

-- Indexes for agent_findings
CREATE INDEX IF NOT EXISTS idx_agent_findings_agent_name ON agent_findings(agent_name);
CREATE INDEX IF NOT EXISTS idx_agent_findings_finding_type ON agent_findings(finding_type);
CREATE INDEX IF NOT EXISTS idx_agent_findings_user_id ON agent_findings(user_id);
CREATE INDEX IF NOT EXISTS idx_agent_findings_project_id ON agent_findings(project_id);
CREATE INDEX IF NOT EXISTS idx_agent_findings_confidence ON agent_findings(confidence);
CREATE INDEX IF NOT EXISTS idx_agent_findings_created_at ON agent_findings(created_at DESC);

-- Agent Checkpoints Table (for workflow state persistence)
CREATE TABLE IF NOT EXISTS agent_checkpoints (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_name VARCHAR(100) NOT NULL,
    workflow_id VARCHAR(255) NOT NULL,
    checkpoint_name VARCHAR(100) NOT NULL,
    state_data JSONB NOT NULL DEFAULT '{}',
    project_id UUID,
    user_id VARCHAR(255),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Unique constraint for workflow checkpoints
    UNIQUE(agent_name, workflow_id, checkpoint_name),
    
    -- Foreign key constraint
    CONSTRAINT agent_checkpoints_project_fk FOREIGN KEY (project_id) REFERENCES archon_projects(id) ON DELETE CASCADE
);

-- Indexes for agent_checkpoints
CREATE INDEX IF NOT EXISTS idx_agent_checkpoints_agent_workflow ON agent_checkpoints(agent_name, workflow_id);
CREATE INDEX IF NOT EXISTS idx_agent_checkpoints_project_id ON agent_checkpoints(project_id);
CREATE INDEX IF NOT EXISTS idx_agent_checkpoints_created_at ON agent_checkpoints(created_at DESC);

-- Query Routes Table (for routing optimization)
CREATE TABLE IF NOT EXISTS query_routes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    query_hash VARCHAR(64) NOT NULL, -- Hash of the query for deduplication
    query_text TEXT NOT NULL,
    route_decision VARCHAR(50) NOT NULL, -- 'vector', 'keyword', 'hybrid', 'cached'
    performance_score NUMERIC(3,2) DEFAULT 0.5,
    execution_time_ms INTEGER,
    result_quality_score NUMERIC(3,2),
    agent_name VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Unique constraint for query hash
    UNIQUE(query_hash)
);

-- Indexes for query_routes
CREATE INDEX IF NOT EXISTS idx_query_routes_hash ON query_routes(query_hash);
CREATE INDEX IF NOT EXISTS idx_query_routes_agent ON query_routes(agent_name);
CREATE INDEX IF NOT EXISTS idx_query_routes_performance ON query_routes(performance_score DESC);
CREATE INDEX IF NOT EXISTS idx_query_routes_created_at ON query_routes(created_at DESC);

-- Hallucination Checks Table (for AI output validation)
CREATE TABLE IF NOT EXISTS hallucination_checks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_name VARCHAR(100) NOT NULL,
    query_text TEXT NOT NULL,
    response_text TEXT NOT NULL,
    validation_result VARCHAR(20) NOT NULL, -- 'valid', 'hallucination', 'uncertain'
    confidence_score NUMERIC(3,2) DEFAULT 0.5,
    validation_method VARCHAR(50), -- 'cross_reference', 'fact_check', 'consistency'
    evidence JSONB DEFAULT '{}',
    user_id VARCHAR(255),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for hallucination_checks
CREATE INDEX IF NOT EXISTS idx_hallucination_checks_agent ON hallucination_checks(agent_name);
CREATE INDEX IF NOT EXISTS idx_hallucination_checks_result ON hallucination_checks(validation_result);
CREATE INDEX IF NOT EXISTS idx_hallucination_checks_confidence ON hallucination_checks(confidence_score);
CREATE INDEX IF NOT EXISTS idx_hallucination_checks_created_at ON hallucination_checks(created_at DESC);

-- Update triggers for updated_at columns
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language plpgsql;

-- Apply update triggers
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

-- Row Level Security (RLS) policies
-- Note: Adjust these based on your authentication system

-- Enable RLS on all tables
ALTER TABLE agent_memories ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_findings ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_checkpoints ENABLE ROW LEVEL SECURITY;
ALTER TABLE query_routes ENABLE ROW LEVEL SECURITY;
ALTER TABLE hallucination_checks ENABLE ROW LEVEL SECURITY;

-- Create basic policies (adjust as needed for your auth system)
-- These allow service role full access
CREATE POLICY "Enable all access for service role" ON agent_memories
    FOR ALL USING (current_setting('request.jwt.claims', true)::json ->> 'role' = 'service_role');

CREATE POLICY "Enable all access for service role" ON agent_findings
    FOR ALL USING (current_setting('request.jwt.claims', true)::json ->> 'role' = 'service_role');

CREATE POLICY "Enable all access for service role" ON agent_checkpoints
    FOR ALL USING (current_setting('request.jwt.claims', true)::json ->> 'role' = 'service_role');

CREATE POLICY "Enable all access for service role" ON query_routes
    FOR ALL USING (current_setting('request.jwt.claims', true)::json ->> 'role' = 'service_role');

CREATE POLICY "Enable all access for service role" ON hallucination_checks
    FOR ALL USING (current_setting('request.jwt.claims', true)::json ->> 'role' = 'service_role');

-- Grant permissions to authenticated users
GRANT ALL ON agent_memories TO authenticated;
GRANT ALL ON agent_findings TO authenticated;
GRANT ALL ON agent_checkpoints TO authenticated;
GRANT ALL ON query_routes TO authenticated;
GRANT ALL ON hallucination_checks TO authenticated;

-- Grant permissions to service role
GRANT ALL ON agent_memories TO service_role;
GRANT ALL ON agent_findings TO service_role;
GRANT ALL ON agent_checkpoints TO service_role;
GRANT ALL ON query_routes TO service_role;
GRANT ALL ON hallucination_checks TO service_role;

-- Comments for documentation
COMMENT ON TABLE agent_memories IS 'Long-term memory storage for AI agents';
COMMENT ON TABLE agent_findings IS 'Insights and discoveries made by AI agents';
COMMENT ON TABLE agent_checkpoints IS 'Workflow state persistence for agent orchestration';
COMMENT ON TABLE query_routes IS 'Query routing optimization data';
COMMENT ON TABLE hallucination_checks IS 'AI output validation and fact-checking results';

COMMENT ON COLUMN agent_memories.memory_type IS 'Type: conversation, learning, context, preference';
COMMENT ON COLUMN agent_memories.importance IS 'Importance score 1-10 for memory prioritization';
COMMENT ON COLUMN agent_findings.confidence IS 'Confidence score 0.0-1.0 for finding reliability';
COMMENT ON COLUMN agent_findings.finding_type IS 'Type: insight, pattern, recommendation, warning';

-- Sample data for testing (optional - remove in production)
-- INSERT INTO agent_memories (agent_name, memory_type, content, metadata, tags, importance) 
-- VALUES 
--     ('TestAgent', 'learning', 'User prefers TypeScript over JavaScript', '{"context": "code_generation"}', '{"typescript", "preferences"}', 8),
--     ('TestAgent', 'conversation', 'Discussed authentication patterns', '{"session_id": "test123"}', '{"auth", "patterns"}', 6);

-- INSERT INTO agent_findings (agent_name, finding_type, title, description, confidence, evidence)
-- VALUES 
--     ('TestAgent', 'pattern', 'Frequent API timeout patterns', 'Users consistently experience timeouts with large data requests', 0.85, '{"samples": 15, "avg_timeout": "30s"}'),
--     ('TestAgent', 'recommendation', 'Implement caching layer', 'Performance could be improved with Redis caching', 0.92, '{"performance_gain": "40%", "implementation_time": "2 days"}');

-- Create indexes for full-text search on content
CREATE INDEX IF NOT EXISTS idx_agent_memories_content_search ON agent_memories USING GIN(to_tsvector('english', content));
CREATE INDEX IF NOT EXISTS idx_agent_findings_description_search ON agent_findings USING GIN(to_tsvector('english', description));

-- Success message
DO $$ 
BEGIN 
    RAISE NOTICE 'Agent memory system tables created successfully!';
    RAISE NOTICE 'Tables created: agent_memories, agent_findings, agent_checkpoints, query_routes, hallucination_checks';
    RAISE NOTICE 'All indexes, triggers, and RLS policies have been applied.';
END $$;