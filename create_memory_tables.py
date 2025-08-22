#!/usr/bin/env python3
"""
Quick script to create agent memory tables in Supabase.
"""

import os
import sys
from supabase import create_client

def create_memory_tables():
    """Create agent memory tables in Supabase."""
    
    # Get Supabase credentials
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_SERVICE_KEY")
    
    if not supabase_url or not supabase_key:
        print("❌ Error: SUPABASE_URL and SUPABASE_SERVICE_KEY environment variables required")
        return False
    
    try:
        print(f"🔗 Connecting to Supabase: {supabase_url}")
        supabase = create_client(supabase_url, supabase_key)
        
        # Simple agent memories table
        print("📝 Creating agent_memories table...")
        supabase.rpc('exec_sql', {
            'query': '''
                CREATE TABLE IF NOT EXISTS agent_memories (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    agent_name VARCHAR(100) NOT NULL,
                    memory_type VARCHAR(50) NOT NULL,
                    content TEXT NOT NULL,
                    metadata JSONB DEFAULT '{}',
                    user_id VARCHAR(255),
                    project_id VARCHAR(255),
                    tags TEXT[] DEFAULT '{}',
                    importance INTEGER DEFAULT 5,
                    created_at TIMESTAMPTZ DEFAULT NOW(),
                    expires_at TIMESTAMPTZ
                );
                
                CREATE INDEX IF NOT EXISTS idx_agent_memories_agent_name ON agent_memories(agent_name);
                CREATE INDEX IF NOT EXISTS idx_agent_memories_memory_type ON agent_memories(memory_type);
                CREATE INDEX IF NOT EXISTS idx_agent_memories_importance ON agent_memories(importance);
                CREATE INDEX IF NOT EXISTS idx_agent_memories_created_at ON agent_memories(created_at DESC);
            '''
        }).execute()
        
        # Simple agent findings table  
        print("🔍 Creating agent_findings table...")
        supabase.rpc('exec_sql', {
            'query': '''
                CREATE TABLE IF NOT EXISTS agent_findings (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    agent_name VARCHAR(100) NOT NULL,
                    finding_type VARCHAR(50) NOT NULL,
                    title VARCHAR(255) NOT NULL,
                    description TEXT NOT NULL,
                    confidence NUMERIC(3,2) DEFAULT 0.5,
                    evidence JSONB DEFAULT '{}',
                    project_id VARCHAR(255),
                    user_id VARCHAR(255),
                    created_at TIMESTAMPTZ DEFAULT NOW()
                );
                
                CREATE INDEX IF NOT EXISTS idx_agent_findings_agent_name ON agent_findings(agent_name);
                CREATE INDEX IF NOT EXISTS idx_agent_findings_finding_type ON agent_findings(finding_type);
                CREATE INDEX IF NOT EXISTS idx_agent_findings_confidence ON agent_findings(confidence);
                CREATE INDEX IF NOT EXISTS idx_agent_findings_created_at ON agent_findings(created_at DESC);
            '''
        }).execute()
        
        print("✅ Agent memory tables created successfully!")
        
        # Test table creation by inserting a sample record
        print("🧪 Testing table with sample data...")
        
        sample_memory = {
            "agent_name": "TestAgent",
            "memory_type": "learning", 
            "content": "User prefers detailed explanations over brief summaries",
            "metadata": {"context": "user_interaction"},
            "tags": ["preferences", "communication"],
            "importance": 7
        }
        
        result = supabase.table("agent_memories").insert(sample_memory).execute()
        memory_id = result.data[0]['id']
        print(f"✅ Sample memory created with ID: {memory_id}")
        
        # Test recall
        memories = supabase.table("agent_memories")\
            .select("*")\
            .eq("agent_name", "TestAgent")\
            .execute()
        
        print(f"✅ Successfully recalled {len(memories.data)} memories")
        
        # Clean up test data
        supabase.table("agent_memories").delete().eq("id", memory_id).execute()
        print("🧹 Cleaned up test data")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        return False

if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    success = create_memory_tables()
    sys.exit(0 if success else 1)