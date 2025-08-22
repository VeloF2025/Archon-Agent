#!/usr/bin/env python3
"""
Apply agent memory system migration to Supabase.
This script executes the consolidated migration SQL file.
"""

import os
import sys
import psycopg2
from urllib.parse import urlparse

def apply_migration():
    """Apply the agent memory migration to Supabase."""
    
    # Get Supabase connection URL
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_SERVICE_KEY")
    
    if not supabase_url:
        print("❌ Error: SUPABASE_URL environment variable required")
        return False
    
    # Construct PostgreSQL connection string
    # Supabase URLs are like: https://xyz.supabase.co
    # PostgreSQL URLs are like: postgresql://postgres.xyz:[password]@aws-0-region.pooler.supabase.com:5432/postgres
    
    print("🔗 Setting up database connection...")
    
    # Parse the Supabase URL to get the project ID
    parsed = urlparse(supabase_url)
    project_id = parsed.hostname.split('.')[0]
    
    # We need the database password from user
    db_password = os.getenv("SUPABASE_DB_PASSWORD")
    if not db_password:
        print("❌ Error: SUPABASE_DB_PASSWORD environment variable required")
        print("💡 This is your Supabase database password (not the API key)")
        print("💡 You can find it in your Supabase project settings")
        return False
    
    # Construct connection string
    # Note: The exact pooler URL format may vary by Supabase region
    db_url = f"postgresql://postgres.{project_id}:{db_password}@aws-0-us-west-1.pooler.supabase.com:5432/postgres"
    
    try:
        print(f"🔗 Connecting to database...")
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        
        # Read the migration file
        print("📝 Reading migration file...")
        with open('migration/apply_migrations.sql', 'r') as f:
            migration_sql = f.read()
        
        print("🚀 Executing migration...")
        cur.execute(migration_sql)
        conn.commit()
        
        print("✅ Migration completed successfully!")
        
        # Verify tables were created
        print("🔍 Verifying table creation...")
        cur.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name IN (
                'migration_log', 
                'agent_memories', 
                'agent_findings', 
                'agent_checkpoints', 
                'query_routes', 
                'hallucination_checks'
            )
            ORDER BY table_name;
        """)
        
        tables = cur.fetchall()
        print(f"📊 Created {len(tables)} tables:")
        for table in tables:
            print(f"  ✅ {table[0]}")
        
        cur.close()
        conn.close()
        
        if len(tables) == 6:
            print("🎉 All agent memory tables created successfully!")
            return True
        else:
            print(f"⚠️ Expected 6 tables but found {len(tables)}")
            return False
        
    except psycopg2.Error as e:
        print(f"❌ Database error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    # Load environment variables
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        print("⚠️ python-dotenv not installed, relying on environment variables")
    
    print("🤖 Archon Agent Memory System Migration")
    print("=" * 50)
    
    success = apply_migration()
    
    if success:
        print("\n🚀 Migration completed successfully!")
        print("📋 Agent memory system is now ready for use")
        print("🔧 All tables, indexes, triggers, and views created")
    else:
        print("\n❌ Migration failed")
        print("💡 Alternative: Copy migration/apply_migrations.sql and run in Supabase SQL Editor")
    
    sys.exit(0 if success else 1)