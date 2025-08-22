#!/usr/bin/env python3
"""
Check Archon Agent Knowledge Base
Shows all memories and findings built across connected projects
"""

import os
import sys
from supabase import create_client

def check_agent_knowledge():
    """Display comprehensive agent knowledge status."""
    
    supabase_url = os.getenv("SUPABASE_URL") 
    supabase_key = os.getenv("SUPABASE_SERVICE_KEY")
    
    if not supabase_url or not supabase_key:
        print("❌ Error: SUPABASE_URL and SUPABASE_SERVICE_KEY environment variables required")
        return
    
    print("🧠 ARCHON AGENT KNOWLEDGE BASE")
    print("=" * 50)
    
    try:
        supabase = create_client(supabase_url, supabase_key)
        
        # Get all memories
        memories = supabase.table('agent_memories').select('*').order('created_at', desc=True).execute()
        
        print(f"\n📝 AGENT MEMORIES ({len(memories.data)} total)")
        print("-" * 40)
        
        for memory in memories.data:
            print(f"🤖 Agent: {memory['agent_name']}")
            print(f"📁 Project: {memory['project_id']}")
            print(f"🏷️ Type: {memory['memory_type']}")
            print(f"⭐ Importance: {memory['importance']}/10")
            print(f"📄 Content: {memory['content']}")
            print(f"🏷️ Tags: {', '.join(memory['tags'])}")
            print(f"📅 Created: {memory['created_at'][:19]}")
            print()
        
        # Get all findings  
        findings = supabase.table('agent_findings').select('*').order('created_at', desc=True).execute()
        
        print(f"🔍 AGENT FINDINGS ({len(findings.data)} total)")
        print("-" * 40)
        
        for finding in findings.data:
            print(f"🤖 Agent: {finding['agent_name']}")
            print(f"📁 Project: {finding['project_id']}")
            print(f"🎯 Type: {finding['finding_type']}")
            print(f"📋 Title: {finding['title']}")
            print(f"📄 Description: {finding['description']}")
            print(f"🎯 Confidence: {finding['confidence']}")
            print(f"📅 Created: {finding['created_at'][:19]}")
            print()
        
        # Knowledge summary by project
        print("📊 KNOWLEDGE SUMMARY BY PROJECT")
        print("-" * 40)
        
        project_memories = {}
        for memory in memories.data:
            proj = memory['project_id']
            if proj not in project_memories:
                project_memories[proj] = []
            project_memories[proj].append(memory)
        
        for project, mems in project_memories.items():
            tags = set()
            for mem in mems:
                tags.update(mem['tags'])
            
            print(f"📁 {project}")
            print(f"   📝 Memories: {len(mems)}")
            print(f"   🏷️ Technologies: {', '.join(sorted(tags))}")
            print()
        
        # Cross-project patterns
        cross_project = [f for f in findings.data if 'cross-project' in f.get('project_id', '')]
        if cross_project:
            print("🔗 CROSS-PROJECT PATTERNS")
            print("-" * 40)
            for finding in cross_project:
                print(f"🎯 {finding['title']}")
                print(f"📄 {finding['description'][:100]}...")
                print()
        
        print("✅ AGENT KNOWLEDGE BASE OPERATIONAL")
        print(f"📊 Total Knowledge Items: {len(memories.data) + len(findings.data)}")
        print(f"🎯 Projects with Knowledge: {len(project_memories)}")
        print(f"🔗 Cross-Project Patterns: {len(cross_project)}")
        
    except Exception as e:
        print(f"❌ Error accessing knowledge base: {e}")

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    check_agent_knowledge()