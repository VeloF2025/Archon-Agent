#!/usr/bin/env python3
"""
Fix all comprehensive agents by adding missing abstract methods
"""

import os
import re
from pathlib import Path

# Map of agents to their class names and descriptions
AGENTS = {
    'builder/comprehensive_builder_agent.py': {
        'class': 'ComprehensiveBuilderAgent',
        'role': 'builder',
        'description': 'Comprehensive Builder Agent responsible for code generation, validation, and construction with ZERO TOLERANCE quality standards.'
    },
    'security/comprehensive_security_agent.py': {
        'class': 'ComprehensiveSecurityAgent', 
        'role': 'security',
        'description': 'Comprehensive Security Agent responsible for OWASP security scanning, vulnerability assessment, and security compliance validation.'
    },
    'testing/comprehensive_testing_agent.py': {
        'class': 'ComprehensiveTestingAgent',
        'role': 'testing', 
        'description': 'Comprehensive Testing Agent responsible for mandatory Playwright E2E testing, unit test generation, and >90% coverage enforcement.'
    },
    'ux/comprehensive_ux_agent.py': {
        'class': 'ComprehensiveUXAgent',
        'role': 'ux',
        'description': 'Comprehensive UX Agent responsible for WCAG accessibility compliance, responsive design validation, and user experience optimization.'
    },
    'architect/enhanced_architect.py': {
        'class': 'EnhancedArchitectAgent',
        'role': 'architect',
        'description': 'Enhanced Architect Agent responsible for architecture decisions, ADR generation, and system design patterns.'
    },
    'automation/auto_accept_learning_agent.py': {
        'class': 'AutoAcceptLearningAgent',
        'role': 'automation',
        'description': 'Auto-Accept Learning Agent responsible for learning approval patterns and safe automation decisions.'
    },
    'workflows/structured_workflow_system.py': {
        'class': 'StructuredWorkflowSystem',
        'role': 'workflow',
        'description': 'Structured Workflow System responsible for TDD workflow enforcement and development process management.'
    },
    'orchestrator/langgraph_orchestrator.py': {
        'class': 'LangGraphOrchestrator',
        'role': 'orchestrator',
        'description': 'LangGraph Orchestrator responsible for parallel agent coordination and workflow management.'
    }
}

def generate_methods(agent_info):
    """Generate the _create_agent and get_system_prompt methods"""
    class_name = agent_info['class']
    role = agent_info['role']
    description = agent_info['description']
    
    return f'''
    def _create_agent(self, **kwargs):
        """Create the PydanticAI agent for {role} operations."""
        from pydantic_ai import Agent
        return Agent(
            model=self.model if hasattr(self, 'model') else 'openai:gpt-4o-mini',
            system_prompt=self.get_system_prompt(),
            **kwargs
        )
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for the {role} agent."""
        return """{description}
        
        Your responsibilities include:
        - Following ZERO TOLERANCE quality standards
        - Implementing comprehensive validation
        - Ensuring security and compliance
        - Maintaining high performance standards
        - Providing detailed documentation
        
        Always prioritize quality, security, and maintainability in your recommendations."""
'''

def fix_agent_file(file_path, agent_info):
    """Fix a single agent file by adding missing methods"""
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        class_name = agent_info['class']
        
        # Check if methods already exist
        if '_create_agent' in content and 'get_system_prompt' in content:
            print(f"OK {class_name} already has required methods")
            return True
        
        # Find the __init__ method
        init_pattern = rf'(\s+def __init__\([^:]+:\s*\n(?:[^\n]*\n)*?.*?)\n\s+async def'
        match = re.search(init_pattern, content, re.MULTILINE | re.DOTALL)
        
        if not match:
            # Try alternative pattern - look for first async def after __init__
            init_pattern = rf'(\s+def __init__\([^:]+:\s*\n(?:[^\n]*\n)*?.*?)\n\s+def'
            match = re.search(init_pattern, content, re.MULTILINE | re.DOTALL)
        
        if not match:
            # Try to find class definition and __init__ end
            init_pattern = rf'(class {class_name}.*?\n(?:[^\n]*\n)*?.*?)\n\s+(async )?def'
            match = re.search(init_pattern, content, re.MULTILINE | re.DOTALL)
        
        if match:
            # Insert methods after __init__ 
            init_section = match.group(1)
            methods = generate_methods(agent_info)
            new_init_section = init_section + methods + '\n'
            
            # Replace in content
            new_content = content.replace(match.group(0), new_init_section + '    ' + (match.group(2) or '') + 'def')
            
            # Write back
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            print(f"FIXED {class_name}")
            return True
        else:
            print(f"ERROR Could not find insertion point in {class_name}")
            return False
            
    except Exception as e:
        print(f"ERROR fixing {file_path}: {e}")
        return False

def main():
    """Fix all agents"""
    base_dir = Path("C:/Jarvis/AI Workspace/Archon/python/src/agents")
    
    print("Fixing all comprehensive agents...")
    print("=" * 50)
    
    fixed = 0
    total = len(AGENTS)
    
    for agent_file, agent_info in AGENTS.items():
        file_path = base_dir / agent_file
        
        if not file_path.exists():
            print(f"File not found: {agent_file}")
            continue
        
        print(f"Fixing: {agent_info['class']}")
        if fix_agent_file(file_path, agent_info):
            fixed += 1
    
    print("=" * 50)
    print(f"Fixed {fixed}/{total} agents")
    
    if fixed == total:
        print("All agents fixed successfully!")
    else:
        print(f"{total - fixed} agents still need manual fixing")

if __name__ == "__main__":
    main()