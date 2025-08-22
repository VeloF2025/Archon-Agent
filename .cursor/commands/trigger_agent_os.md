# Trigger Agent OS Workflow

Triggers the Docker agent orchestration system for spec-driven development.

## Usage

Use this command when you want to leverage the 13 specialized Docker agents for complex development tasks instead of working independently.

## Implementation

```bash
# Full Agent OS workflow for new feature
curl -X POST http://localhost:8052/agent-os/workflow \
  -H "Content-Type: application/json" \
  -d '{
    "feature_description": "{{feature_description}}",
    "user_requirements": "{{user_requirements}}"
  }'

# Individual phases
# 1. Analyze current project state
curl -X POST http://localhost:8052/agent-os/analyze-product \
  -H "Content-Type: application/json" \
  -d '{"user_requirements": "{{requirements}}"}'

# 2. Create technical specification  
curl -X POST http://localhost:8052/agent-os/create-spec \
  -H "Content-Type: application/json" \
  -d '{"feature_description": "{{description}}"}'

# 3. Generate atomic tasks
curl -X POST http://localhost:8052/agent-os/create-tasks \
  -H "Content-Type: application/json" \
  -d '{}'

# 4. Execute with 13 specialized agents
curl -X POST http://localhost:8052/agent-os/execute-tasks \
  -H "Content-Type: application/json" \
  -d '{}'

# 5. Complete and validate
curl -X POST http://localhost:8052/agent-os/complete-tasks \
  -H "Content-Type: application/json" \
  -d '{}'

# Check workflow status
curl -X GET http://localhost:8052/agent-os/status
```

## Available Agents

The Docker system includes 13 specialized agents:
- **document** - Documentation and technical writing
- **rag** - Knowledge retrieval and search
- **context** - Context analysis and management  
- **product** - Product planning and strategy
- **builder** - Core implementation and development
- **security** - Security analysis and validation
- **testing** - Test creation and quality assurance
- **ux** - User experience and interface design
- **architect** - System architecture and design
- **workflow** - Process orchestration and management
- **orchestrator** - Multi-agent coordination
- **automation** - CI/CD and automated processes
- **spec_workflow** - Specification-driven development

## When to Use

- **Complex features** requiring multiple specializations
- **Quality-critical work** needing validation
- **Architecture changes** requiring coordination
- **New feature development** following spec-driven approach
- **Integration tasks** spanning multiple components

## Benefits

- **Zero tolerance quality** with automated validation
- **Memory persistence** across sessions and agents
- **Multi-agent orchestration** for parallel work
- **Spec-driven development** with clear requirements
- **96.5% test coverage** and security scanning