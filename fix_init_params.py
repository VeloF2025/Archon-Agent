#!/usr/bin/env python3
"""
Fix agent __init__ methods to accept model parameter
"""

import os
import re
from pathlib import Path

# Agents that need their __init__ updated
AGENTS = [
    'product/comprehensive_product_agent.py',
    'builder/comprehensive_builder_agent.py', 
    'security/comprehensive_security_agent.py',
    'testing/comprehensive_testing_agent.py',
    'ux/comprehensive_ux_agent.py',
    'architect/enhanced_architect.py',
    'automation/auto_accept_learning_agent.py',
    'workflows/structured_workflow_system.py',
    'orchestrator/langgraph_orchestrator.py'
]

def fix_init_signature(file_path):
    """Fix the __init__ method signature to accept model parameter"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Look for __init__ method signatures that don't have model parameter
        # Pattern to find __init__ methods
        patterns_to_fix = [
            # Pattern 1: def __init__(self, supabase, ...)
            (
                r'def __init__\(self, supabase,([^)]*)\):',
                r'def __init__(self, model: str = "openai:gpt-4o-mini", supabase=None,\1):'
            ),
            # Pattern 2: def __init__(self, project_id: str)
            (
                r'def __init__\(self, project_id: str\):',
                r'def __init__(self, model: str = "openai:gpt-4o-mini", project_id: str = "archon"):'
            ),
        ]
        
        updated = False
        for old_pattern, new_pattern in patterns_to_fix:
            if re.search(old_pattern, content):
                content = re.sub(old_pattern, new_pattern, content)
                updated = True
        
        if updated:
            # Also update super().__init__ calls if needed
            # Update EnhancedBaseAgent calls
            content = re.sub(
                r'super\(\).__init__\("([^"]*)", supabase,([^)]*)\)',
                r'# Initialize with BaseAgent pattern\n        self.model = model\n        self.supabase = supabase or create_client("dummy", "dummy")',
                content
            )
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            print(f"FIXED {file_path.name}")
            return True
        else:
            print(f"OK {file_path.name} - no changes needed")
            return True
            
    except Exception as e:
        print(f"ERROR {file_path}: {e}")
        return False

def main():
    """Fix all agent __init__ signatures"""
    base_dir = Path("C:/Jarvis/AI Workspace/Archon/python/src/agents")
    
    print("Fixing agent __init__ signatures...")
    print("=" * 40)
    
    fixed = 0
    total = len(AGENTS)
    
    for agent_file in AGENTS:
        file_path = base_dir / agent_file
        
        if not file_path.exists():
            print(f"File not found: {agent_file}")
            continue
        
        if fix_init_signature(file_path):
            fixed += 1
    
    print("=" * 40)
    print(f"Processed {fixed}/{total} agents")

if __name__ == "__main__":
    main()