#!/usr/bin/env python3
"""
Universal Archon Integration Setup
Sets up MCP and Docker agent connections for all Claude Code/Cursor instances
"""

import os
import json
import shutil
from pathlib import Path
from typing import List, Dict, Any

class ArchonUniversalSetup:
    """Sets up Archon integration across multiple projects."""
    
    def __init__(self):
        self.archon_docker_url = "http://localhost:8052"
        self.archon_mcp_url = "http://localhost:8051"
        self.archon_server_url = "http://localhost:8181"
        self.archon_ui_url = "http://localhost:3737"
    
    def create_claude_commands(self, project_path: str) -> None:
        """Create Claude Code commands for project."""
        commands_dir = Path(project_path) / ".cursor" / "commands"
        commands_dir.mkdir(parents=True, exist_ok=True)
        
        # Main Archon trigger command
        archon_cmd = commands_dir / "archon_trigger.md"
        archon_cmd.write_text(f"""# 🤖 Trigger Archon Docker Agents

Connects to the centralized Archon Docker agent system for orchestrated development.

## Quick Commands

### Full Agent OS Workflow
```bash
python "C:\\Jarvis\\AI Workspace\\Archon\\trigger_docker_agents.py" workflow --feature "{{feature_description}}" --requirements "{{requirements}}"
```

### Individual Commands
```bash
# Check agent system health
python "C:\\Jarvis\\AI Workspace\\Archon\\trigger_docker_agents.py" health

# Get current workflow status
python "C:\\Jarvis\\AI Workspace\\Archon\\trigger_docker_agents.py" status

# Analyze current project
python "C:\\Jarvis\\AI Workspace\\Archon\\trigger_docker_agents.py" analyze --requirements "{{description}}"

# Create specification
python "C:\\Jarvis\\AI Workspace\\Archon\\trigger_docker_agents.py" spec --feature "{{feature_description}}"

# Generate and execute tasks
python "C:\\Jarvis\\AI Workspace\\Archon\\trigger_docker_agents.py" tasks
python "C:\\Jarvis\\AI Workspace\\Archon\\trigger_docker_agents.py" execute
python "C:\\Jarvis\\AI Workspace\\Archon\\trigger_docker_agents.py" complete
```

## Direct API Access

### Docker Agents (13 specialized agents)
- **URL**: {self.archon_docker_url}
- **Health**: GET {self.archon_docker_url}/health
- **Status**: GET {self.archon_docker_url}/agent-os/status

### Archon Server (Main API)
- **URL**: {self.archon_server_url}
- **Knowledge**: POST {self.archon_server_url}/api/knowledge/search
- **Projects**: GET {self.archon_server_url}/api/projects

### Archon UI (Dashboard)
- **URL**: {self.archon_ui_url}
- **Access**: Open in browser for visual interface

## Available Agents
- document, rag, context, product, builder, security, testing, ux, architect, workflow, orchestrator, automation, spec_workflow

## Usage in Claude Code
1. Use commands above in terminal
2. Or reference this file: @.cursor/commands/archon_trigger.md
3. Connect to centralized Archon system for complex tasks
""")

        # MCP integration command
        mcp_cmd = commands_dir / "archon_mcp.md"
        mcp_cmd.write_text(f"""# 🔗 Archon MCP Integration

Connect to Archon's Model Context Protocol server for enhanced AI capabilities.

## MCP Server Details
- **URL**: {self.archon_mcp_url}
- **Protocol**: HTTP-based MCP
- **Tools**: Knowledge base search, project management, task tracking

## Available Tools
When MCP is connected, you can use:
- `archon:perform_rag_query` - Search knowledge base
- `archon:search_code_examples` - Find code patterns
- `archon:manage_project` - Project operations
- `archon:manage_task` - Task management

## Connection Check
```bash
curl {self.archon_mcp_url}/health
```

## Manual Integration
Add to your Claude Code MCP config:
```json
{{
  "mcpServers": {{
    "archon": {{
      "command": "curl",
      "args": ["{self.archon_mcp_url}"]
    }}
  }}
}}
```
""")

    def create_project_integration(self, project_path: str) -> None:
        """Create project-specific integration files."""
        project_path = Path(project_path)
        
        # Create .archon integration file
        archon_config = project_path / ".archon"
        archon_config.write_text(f"""# Archon Integration Config
ARCHON_DOCKER_URL={self.archon_docker_url}
ARCHON_MCP_URL={self.archon_mcp_url}
ARCHON_SERVER_URL={self.archon_server_url}
ARCHON_UI_URL={self.archon_ui_url}

# Project connected to centralized Archon system
# Use: source .archon to load environment variables
""")
        
        # Create quick access script
        quick_script = project_path / "archon.py"
        quick_script.write_text(f'''#!/usr/bin/env python3
"""Quick Archon access for this project."""

import sys
sys.path.append(r"C:\\Jarvis\\AI Workspace\\Archon")

from trigger_docker_agents import AgentOrchestratorClient
import json

def main():
    if len(sys.argv) < 2:
        print("Usage: python archon.py <command> [args]")
        print("Commands: health, status, analyze, spec, tasks, execute, complete, workflow")
        return
    
    client = AgentOrchestratorClient("{self.archon_docker_url}")
    command = sys.argv[1]
    
    if command == "health":
        result = client.health_check()
    elif command == "status":
        result = client.get_status()
    elif command == "workflow" and len(sys.argv) > 2:
        result = client.run_full_workflow(sys.argv[2])
    else:
        result = {{"error": f"Unknown command: {{command}}"}}
    
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
''')
        
        print(f"✅ Created integration for: {project_path}")

    def setup_all_projects(self, project_paths: List[str]) -> None:
        """Set up integration for all specified projects."""
        print("🚀 Setting up Universal Archon Integration")
        print(f"📡 Docker Agents: {self.archon_docker_url}")
        print(f"🔗 MCP Server: {self.archon_mcp_url}")
        print(f"🖥️ Main Server: {self.archon_server_url}")
        print(f"🌐 UI Dashboard: {self.archon_ui_url}")
        print()
        
        for project_path in project_paths:
            if os.path.exists(project_path):
                print(f"📁 Setting up: {project_path}")
                self.create_claude_commands(project_path)
                self.create_project_integration(project_path)
            else:
                print(f"⚠️ Path not found: {project_path}")
        
        print("\n✅ Universal Archon integration complete!")
        print("\n🎯 Next steps for each project:")
        print("1. Restart Claude Code/Cursor instances")
        print("2. Use @.cursor/commands/archon_trigger.md for commands")
        print("3. Run: python archon.py health")
        print("4. Connect MCP if supported")

def main():
    setup = ArchonUniversalSetup()
    
    # Common project paths - modify these for your specific projects
    project_paths = [
        # r"C:\Jarvis\AI Workspace\Archon",  # Main Archon
        # r"C:\Jarvis\AI Workspace\FiberFlow_React",  # Add your projects here
        # r"C:\Jarvis\AI Workspace\Life-Arrow-v1",
        # r"C:\Your\Other\Project\Path",
    ]
    
    # If no paths specified, ask for input
    if not project_paths or all(path.startswith('#') or not path.strip() for path in project_paths):
        print("📝 Please specify your project paths:")
        print("Current working directory:", os.getcwd())
        
        while True:
            path = input("Enter project path (or 'done' to finish): ").strip()
            if path.lower() == 'done':
                break
            if path and os.path.exists(path):
                project_paths.append(path)
                print(f"✅ Added: {path}")
            elif path:
                print(f"⚠️ Path not found: {path}")
    
    if project_paths:
        setup.setup_all_projects(project_paths)
    else:
        print("❌ No valid project paths provided")

if __name__ == "__main__":
    main()