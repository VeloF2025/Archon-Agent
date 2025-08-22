#!/usr/bin/env python3
"""
Archon Project Activation Script

This script activates Archon integration for any project by:
1. Creating/updating CLAUDE.md with Archon configuration
2. Scanning project for documentation and code patterns
3. Setting up initial tasks based on project context
4. Configuring IDE integration if detected

Usage:
    python archon_activate.py [project_path]
    
Example:
    python archon_activate.py "C:\\Jarvis\\AI Workspace\\MyProject"
"""

import os
import sys
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import argparse
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def detect_project_type(project_path: Path) -> Tuple[str, List[str]]:
    """Detect project type and languages based on file structure."""
    project_type = "generic"
    languages = []
    
    # Check for common project indicators
    if (project_path / "package.json").exists():
        project_type = "javascript"
        languages.append("JavaScript")
        
        # Check for TypeScript
        if (project_path / "tsconfig.json").exists():
            languages.append("TypeScript")
            
        # Check for React
        package_json_path = project_path / "package.json"
        try:
            with open(package_json_path, 'r', encoding='utf-8') as f:
                package_data = json.load(f)
                deps = {**package_data.get('dependencies', {}), **package_data.get('devDependencies', {})}
                if 'react' in deps:
                    project_type = "react"
                elif 'angular' in deps or '@angular/core' in deps:
                    project_type = "angular"
                elif 'vue' in deps:
                    project_type = "vue"
                elif 'next' in deps:
                    project_type = "next"
        except Exception as e:
            logger.warning(f"Could not parse package.json: {e}")
    
    elif (project_path / "requirements.txt").exists() or (project_path / "pyproject.toml").exists():
        project_type = "python"
        languages.append("Python")
        
        # Check for specific frameworks
        if (project_path / "manage.py").exists():
            project_type = "django"
        elif (project_path / "app.py").exists() or any((project_path / "app").glob("*.py")):
            project_type = "flask"
    
    elif (project_path / "pom.xml").exists():
        project_type = "java"
        languages.append("Java")
        
    elif (project_path / "Cargo.toml").exists():
        project_type = "rust"
        languages.append("Rust")
        
    elif (project_path / "go.mod").exists():
        project_type = "go"
        languages.append("Go")
        
    elif any((project_path).glob("*.csproj")):
        project_type = "csharp"
        languages.append("C#")
    
    # Check for Firebase
    if (project_path / "firebase.json").exists():
        languages.append("Firebase")
    
    return project_type, languages

def generate_project_id(project_name: str) -> str:
    """Generate a project ID from project name."""
    # Convert to lowercase, replace spaces and special chars with hyphens
    project_id = project_name.lower()
    project_id = ''.join(c if c.isalnum() else '-' for c in project_id)
    project_id = '-'.join(filter(None, project_id.split('-')))  # Remove empty parts
    
    # Ensure it's not too long
    if len(project_id) > 50:
        project_id = project_id[:50].rstrip('-')
    
    return project_id

def create_archon_claude_md(project_path: Path, project_type: str, languages: List[str]) -> str:
    """Create or update CLAUDE.md with Archon integration."""
    project_name = project_path.name
    project_id = generate_project_id(project_name)
    
    claude_md_content = f"""# CLAUDE.md - {project_name}

## ARCHON INTEGRATION

**Status**: Active
**Project ID**: `{project_id}`
**Activated**: {datetime.now().strftime('%Y-%m-%d %H:%M')}

### Project Context
- **Type**: {project_type}
- **Languages**: {', '.join(languages) if languages else 'Detected automatically'}
- **Path**: {project_path}


### MANDATORY WORKFLOW RULES

#### Before Starting ANY Task:
```javascript
// ALWAYS execute these checks first:
1. archon:manage_task(action="list", project_id="{project_id}", filter_by="status", filter_value="todo")
2. archon:perform_rag_query(query="[relevant feature/pattern]", match_count=5)
3. archon:search_code_examples(query="[implementation pattern]", match_count=3)
```

#### During Development:
```javascript
// Update task status immediately when starting:
archon:manage_task(action="update", task_id="[current_task_id]", update_fields={{"status": "doing"}})

// Search before implementing:
archon:perform_rag_query(query="[specific technical question]")

// Create tasks for discoveries:
archon:manage_task(action="create", project_id="{project_id}", title="[new requirement]")
```

#### After Completing Work:
```javascript
// Mark task complete:
archon:manage_task(action="update", task_id="[task_id]", update_fields={{"status": "done"}})

// Document learnings:
// Add to knowledge base if new patterns discovered
```

### Quick Commands

**Get all project tasks:**
```
Show me all Archon tasks for project {project_id}
```

**Search project knowledge:**
```
Search Archon for [topic] in project {project_id}
```

**Create new task:**
```
Create Archon task: [description] for project {project_id}
```

### Integration Rules

1. **NEVER** start coding without checking Archon tasks
2. **ALWAYS** search Archon before implementing new patterns
3. **UPDATE** task status in real-time as work progresses
4. **CREATE** tasks for any new requirements discovered
5. **SEARCH** knowledge base before asking questions

---
*Archon Integration configured by @Archon activation protocol*
"""
    
    # Write to CLAUDE.md
    claude_md_path = project_path / "CLAUDE.md"
    
    # If CLAUDE.md exists, preserve existing content and add Archon section
    if claude_md_path.exists():
        try:
            with open(claude_md_path, 'r', encoding='utf-8') as f:
                existing_content = f.read()
            
            # Check if already has Archon integration
            if "## ARCHON INTEGRATION" in existing_content:
                # Update existing Archon section
                lines = existing_content.split('\n')
                new_lines = []
                in_archon_section = False
                archon_end_found = False
                
                for line in lines:
                    if line.strip() == "## ARCHON INTEGRATION":
                        in_archon_section = True
                        # Add the new Archon section
                        new_lines.extend(claude_md_content.split('\n')[2:])  # Skip title and empty line
                        continue
                    elif in_archon_section and line.startswith('#') and not line.startswith('###'):
                        # Found next section, stop replacing
                        in_archon_section = False
                        archon_end_found = True
                        new_lines.append(line)
                    elif in_archon_section:
                        # Skip old Archon content
                        continue
                    else:
                        new_lines.append(line)
                
                existing_content = '\n'.join(new_lines)
            else:
                # Add Archon integration at the top
                archon_section = '\n'.join(claude_md_content.split('\n')[2:])  # Skip title
                existing_content = archon_section + '\n\n' + existing_content
        except Exception as e:
            logger.warning(f"Could not read existing CLAUDE.md: {e}")
            existing_content = claude_md_content
    else:
        existing_content = claude_md_content
    
    # Write the final content
    with open(claude_md_path, 'w', encoding='utf-8') as f:
        f.write(existing_content)
    
    logger.info(f"✅ CLAUDE.md updated at {claude_md_path}")
    return project_id

def scan_project_documentation(project_path: Path) -> List[str]:
    """Scan project for documentation files to index."""
    doc_files = []
    
    # Common documentation patterns
    patterns = [
        "README.md", "README.rst", "README.txt",
        "CHANGELOG.md", "HISTORY.md",
        "CONTRIBUTING.md", "DEVELOPMENT.md",
        "API.md", "ARCHITECTURE.md",
        "docs/**/*.md", "documentation/**/*.md",
        "*.md"  # Any markdown in root
    ]
    
    for pattern in patterns:
        if '**' in pattern:
            # Recursive search
            parts = pattern.split('/')
            if len(parts) == 3 and parts[1] == '**':
                doc_dir = project_path / parts[0]
                if doc_dir.exists():
                    for file in doc_dir.rglob(parts[2]):
                        if file.is_file():
                            doc_files.append(str(file.relative_to(project_path)))
        else:
            file_path = project_path / pattern
            if file_path.exists():
                doc_files.append(pattern)
    
    return doc_files

def create_initial_tasks(project_path: Path, project_type: str, project_id: str) -> List[Dict]:
    """Create initial tasks based on project type."""
    tasks = [
        {
            "id": str(uuid.uuid4()),
            "title": f"Architecture review for {project_path.name}",
            "description": "Review project architecture and identify improvement opportunities",
            "status": "todo",
            "priority": "medium",
            "project_id": project_id,
            "created_at": datetime.now().isoformat(),
            "tags": ["architecture", "review"]
        }
    ]
    
    # Add project-type specific tasks
    if project_type in ["react", "angular", "vue", "javascript"]:
        tasks.extend([
            {
                "id": str(uuid.uuid4()),
                "title": "Analyze bundle size and performance",
                "description": "Review build output and identify optimization opportunities",
                "status": "todo",
                "priority": "low",
                "project_id": project_id,
                "created_at": datetime.now().isoformat(),
                "tags": ["performance", "optimization"]
            },
            {
                "id": str(uuid.uuid4()),
                "title": "Review component structure and patterns",
                "description": "Ensure consistent component patterns and identify reusable components",
                "status": "todo",
                "priority": "medium", 
                "project_id": project_id,
                "created_at": datetime.now().isoformat(),
                "tags": ["components", "patterns"]
            }
        ])
    
    if project_type == "python":
        tasks.extend([
            {
                "id": str(uuid.uuid4()),
                "title": "Review dependencies and security",
                "description": "Check requirements.txt for outdated or vulnerable packages",
                "status": "todo",
                "priority": "high",
                "project_id": project_id,
                "created_at": datetime.now().isoformat(),
                "tags": ["security", "dependencies"]
            }
        ])
    
    # General tasks for all projects
    tasks.extend([
        {
            "id": str(uuid.uuid4()),
            "title": "Test coverage analysis",
            "description": "Analyze current test coverage and identify gaps",
            "status": "todo",
            "priority": "medium",
            "project_id": project_id,
            "created_at": datetime.now().isoformat(),
            "tags": ["testing", "coverage"]
        },
        {
            "id": str(uuid.uuid4()),
            "title": "Documentation needs assessment", 
            "description": "Review existing documentation and identify areas for improvement",
            "status": "todo",
            "priority": "low",
            "project_id": project_id,
            "created_at": datetime.now().isoformat(),
            "tags": ["documentation"]
        }
    ])
    
    return tasks

def setup_ide_integration(project_path: Path, project_id: str):
    """Setup IDE integration if supported IDEs are detected."""
    
    # Check for Cursor IDE
    cursor_dir = project_path / ".cursor"
    if cursor_dir.exists() or os.path.exists(os.path.expanduser("~/.cursor")):
        rules_path = cursor_dir / "rules"
        if not cursor_dir.exists():
            cursor_dir.mkdir()
            
        # Add Archon rules to cursor
        archon_rules = f"""
# Archon Integration Rules for {project_path.name}
# Project ID: {project_id}

Before starting any task:
1. Check Archon tasks: archon:manage_task(action="list", project_id="{project_id}")
2. Search knowledge: archon:perform_rag_query(query="[relevant topic]")
3. Find examples: archon:search_code_examples(query="[pattern]")

Always update task status when starting work:
archon:manage_task(action="update", task_id="[task_id]", update_fields={{"status": "doing"}})

Document learnings in Archon knowledge base when discovering new patterns.
"""
        
        with open(rules_path, 'w', encoding='utf-8') as f:
            f.write(archon_rules)
        
        logger.info("✅ Cursor IDE integration configured")

def create_knowledge_index(project_path: Path, project_id: str, doc_files: List[str]) -> Dict:
    """Create initial knowledge index for the project."""
    
    knowledge_index = {
        "project_id": project_id,
        "project_name": project_path.name,
        "project_path": str(project_path),
        "created_at": datetime.now().isoformat(),
        "documentation_files": doc_files,
        "indexed_files": [],
        "patterns": [],
        "components": [],
        "services": [],
        "last_scan": datetime.now().isoformat()
    }
    
    # Try to identify key files based on project structure
    common_files = []
    for file_path in project_path.rglob("*"):
        if file_path.is_file() and file_path.suffix in ['.ts', '.js', '.tsx', '.jsx', '.py', '.java', '.rs', '.go', '.cs']:
            rel_path = str(file_path.relative_to(project_path))
            # Focus on important files (avoid node_modules, build dirs, etc.)
            if not any(skip in rel_path for skip in ['node_modules', 'build', 'dist', '__pycache__', '.git']):
                common_files.append(rel_path)
    
    knowledge_index["code_files"] = common_files[:50]  # Limit to first 50 files
    
    return knowledge_index

def save_project_data(project_path: Path, project_id: str, tasks: List[Dict], knowledge_index: Dict):
    """Save project data to local files for reference."""
    
    # Create initial_tasks.json
    tasks_path = project_path / "initial_tasks.json"
    with open(tasks_path, 'w', encoding='utf-8') as f:
        json.dump(tasks, f, indent=2)
    
    # Create knowledge_index.json
    knowledge_path = project_path / "knowledge_index.json"
    with open(knowledge_path, 'w', encoding='utf-8') as f:
        json.dump(knowledge_index, f, indent=2)
    
    logger.info(f"✅ Project data saved to {tasks_path} and {knowledge_path}")

def main():
    """Main activation function."""
    parser = argparse.ArgumentParser(description='Activate Archon integration for a project')
    parser.add_argument('project_path', help='Path to the project directory')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    project_path = Path(args.project_path).resolve()
    
    if not project_path.exists():
        logger.error(f"❌ Project path does not exist: {project_path}")
        return 1
    
    if not project_path.is_dir():
        logger.error(f"❌ Project path is not a directory: {project_path}")
        return 1
    
    logger.info(f"🚀 Activating Archon for project: {project_path.name}")
    logger.info(f"📍 Project path: {project_path}")
    
    try:
        # Step 1: Detect project type
        logger.info("🔍 Detecting project type...")
        project_type, languages = detect_project_type(project_path)
        logger.info(f"   Project type: {project_type}")
        logger.info(f"   Languages: {', '.join(languages) if languages else 'None detected'}")
        
        # Step 2: Create/update CLAUDE.md
        logger.info("📝 Creating/updating CLAUDE.md...")
        project_id = create_archon_claude_md(project_path, project_type, languages)
        
        # Step 3: Scan documentation
        logger.info("📚 Scanning project documentation...")
        doc_files = scan_project_documentation(project_path)
        logger.info(f"   Found {len(doc_files)} documentation files")
        
        # Step 4: Create initial tasks
        logger.info("📋 Creating initial tasks...")
        tasks = create_initial_tasks(project_path, project_type, project_id)
        logger.info(f"   Created {len(tasks)} initial tasks")
        
        # Step 5: Setup IDE integration
        logger.info("🔧 Setting up IDE integration...")
        setup_ide_integration(project_path, project_id)
        
        # Step 6: Create knowledge index
        logger.info("🧠 Creating knowledge index...")
        knowledge_index = create_knowledge_index(project_path, project_id, doc_files)
        
        # Step 7: Save project data
        logger.info("💾 Saving project data...")
        save_project_data(project_path, project_id, tasks, knowledge_index)
        
        # Success summary
        logger.info("✅ Archon activation completed successfully!")
        logger.info(f"   Project ID: {project_id}")
        logger.info(f"   Tasks created: {len(tasks)}")
        logger.info(f"   Documentation files found: {len(doc_files)}")
        logger.info("   CLAUDE.md updated with Archon integration")
        
        print(f"""
🎉 ARCHON ACTIVATION COMPLETE

Project: {project_path.name}
Project ID: {project_id}
Type: {project_type}
Languages: {', '.join(languages) if languages else 'Auto-detected'}

Next Steps:
1. Use @Archon commands in your development workflow
2. Check tasks: archon:manage_task(action="list", project_id="{project_id}")
3. Search knowledge: archon:perform_rag_query(query="your question")
4. Review CLAUDE.md for workflow rules

Files created/updated:
- CLAUDE.md (Archon integration rules)
- initial_tasks.json (Initial task list)
- knowledge_index.json (Project knowledge index)
""")
        
        return 0
        
    except Exception as e:
        logger.error(f"❌ Archon activation failed: {str(e)}")
        logger.debug("Exception details:", exc_info=True)
        return 1

if __name__ == "__main__":
    sys.exit(main())