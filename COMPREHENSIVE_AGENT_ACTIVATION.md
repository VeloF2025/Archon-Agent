# Archon Comprehensive Agent System - Full Activation Guide

## ✅ CONFIRMED: All Agents Are Integrated and Auto-Activated

When Archon starts, the following comprehensive agent system is automatically initialized:

## Auto-Activation Sequence

### 1. **MCP Server Startup** (Port 8051)
When the MCP server starts, it automatically registers:
- ✅ RAG module (original)
- ✅ Project module (if enabled)
- ✅ **Enhanced Agent Tools module** (NEW - includes all comprehensive agents)

### 2. **Agents Service Startup** (Port 8052)
When the agents service starts, it automatically:
- ✅ Fetches credentials from main server
- ✅ **Initializes ALL comprehensive agents via `initialize_agents.py`**
- ✅ Registers agents in the service registry

### 3. **Automatic Agent Initialization**
The `AgentSystemInitializer` automatically starts:

```python
# This happens automatically on Archon startup:
1. Knowledge Graph Connection (if Neo4j configured)
2. Context Manager Agent (Agent-OS patterns)
3. All Comprehensive Agents:
   - Product Agent (ZERO TOLERANCE standards)
   - Builder Agent (hallucination prevention)
   - Security Agent (OWASP compliance)
   - Testing Agent (mandatory Playwright)
   - UX Agent (WCAG compliance)
   - Architect Agent (ADR generation)
   - Auto-Accept Learning Agent (approval patterns)
4. Structured Workflow System (TDD enforcement)
5. LangGraph Orchestrator (pre/post-flight checks)
6. MCP Tools Verification
7. Startup Health Checks
```

## Available MCP Tools (Auto-Registered)

When you use Claude/Cursor with Archon, these tools are immediately available:

### Context Management (Agent-OS Inspired)
- `archon:context.fetch_with_dedup` - Fetch with deduplication
- `archon:context.check_in_context` - Check if already cached
- `archon:context.extract_selective` - Extract only relevant sections

### RAG & Knowledge Tools
- `archon:rag.intelligent_query` - Smart routing (vector/graph/hybrid)
- `archon:rag.search_code_examples` - Find implementation patterns
- `archon:kg.validate_code` - Prevent hallucinations
- `archon:kg.find_conflicts` - Detect knowledge conflicts

### Comprehensive Agent Tools
- `archon:product.create_user_story` - Generate comprehensive user stories
- `archon:builder.build_with_validation` - Build with quality gates
- `archon:security.comprehensive_scan` - OWASP security scanning
- `archon:testing.create_test_plan` - Generate test plans with coverage
- `archon:ux.conduct_audit` - UX/accessibility audit

### Workflow & Orchestration
- `archon:workflow.execute` - Run structured workflows (TDD)
- `archon:orchestrator.execute_parallel` - Parallel agent execution
- `archon:orchestrator.analyze_complexity` - Task complexity analysis

### Automation & Learning
- `archon:automation.record_approval` - Learn approval patterns
- `archon:automation.predict_approval` - Check auto-approval eligibility
- `archon:automation.get_patterns` - Export patterns for Claude

## Verification Commands

### Check Agent System Status
```python
# From Python/IPython
from src.agents.initialize_agents import get_agent_system_status
status = get_agent_system_status()
print(status)
```

### Check Available Agents via API
```bash
# Check agents service health
curl http://localhost:8052/health

# List available agents
curl http://localhost:8052/agents
```

### Check MCP Tools
```javascript
// From Claude/Cursor
archon:list_tools()

// Should show categories:
// - rag, kg, context, product, builder, security, 
// - testing, ux, workflow, orchestrator, automation
```

## Docker Integration

The system is fully integrated into Docker Compose:

```yaml
archon-mcp:
  # MCP Server with Enhanced Agent Tools
  ports: 8051
  environment:
    - ENHANCED_AGENTS_ENABLED=true

archon-agents:
  # Agents Service with all Comprehensive Agents
  ports: 8052
  environment:
    - AUTO_INITIALIZE_AGENTS=true
```

## What Happens on Archon Activation

1. **Docker containers start** → All services spin up
2. **MCP server initializes** → Enhanced tools registered
3. **Agents service starts** → All agents initialized
4. **Context Manager ready** → Deduplication active
5. **Workflow templates loaded** → TDD patterns ready
6. **Orchestrator online** → Pre/post-flight checks enabled
7. **Knowledge Graph connected** → If Neo4j configured
8. **Health checks pass** → System ready

## Usage After Activation

### Immediate Availability
As soon as Archon is running, you can:

```javascript
// Use context manager for efficient queries
archon:context.fetch_with_dedup(
  query="user authentication",
  extraction_strategy="selective"
)

// Execute structured workflows
archon:workflow.execute(
  template="feature-implementation",
  inputs={task: "add login feature"}
)

// Run comprehensive security scan
archon:security.comprehensive_scan(
  directory="./src",
  scan_types=["owasp", "secrets", "dependencies"]
)

// Learn from approval patterns
archon:automation.record_approval(
  action_category="file_edit",
  decision="approved"
)
```

### No Manual Initialization Required
❌ You DON'T need to:
- Manually start agents
- Initialize context manager
- Load workflow templates
- Connect knowledge graph
- Register MCP tools

✅ Everything is **AUTOMATICALLY** initialized when Archon starts!

## Monitoring Initialization

### View Logs
```bash
# MCP Server logs (shows tool registration)
docker logs archon-mcp

# Agents Service logs (shows agent initialization)
docker logs archon-agents
```

### Expected Log Output
```
🚀 Starting Archon Agent System initialization...
✓ Knowledge Graph connected (if configured)
✓ Context Manager Agent initialized (Agent-OS patterns)
✓ ComprehensiveProductAgent initialized
✓ ComprehensiveBuilderAgent initialized
✓ ComprehensiveSecurityAgent initialized
✓ ComprehensiveTestingAgent initialized
✓ ComprehensiveUXAgent initialized
✓ EnhancedArchitectAgent initialized
✓ AutoAcceptLearningAgent initialized
✓ Structured Workflow System initialized
  Available workflows: feature-implementation, bug-fix
✓ LangGraph Orchestrator initialized (with pre/post-flight checks)
✓ MCP Tools verified: 45+ tools in categories: rag, kg, context, product, builder, security, testing, ux, workflow, orchestrator, automation
🔍 Startup checks: 3 passed, 0 failed
✅ Agent System initialization complete!
```

## Troubleshooting

### If agents aren't available:
1. Check Docker containers are running: `docker ps`
2. Check MCP server logs: `docker logs archon-mcp`
3. Check agents service logs: `docker logs archon-agents`
4. Verify environment variables in `.env`

### If specific agent fails:
- Individual agent failures don't stop the system
- Check logs for specific error messages
- Basic agents will still work even if enhanced ones fail

## Summary

**ALL comprehensive agents and systems are AUTOMATICALLY activated when Archon starts!**

- ✅ Context Manager with deduplication
- ✅ All Comprehensive Agents (Product, Builder, Security, Testing, UX)
- ✅ Structured Workflow System
- ✅ LangGraph Orchestrator with pre/post-flight
- ✅ Auto-Accept Learning System
- ✅ Enhanced MCP Tools (45+ tools)
- ✅ Knowledge Graph (if Neo4j configured)

**No manual initialization required - just start Archon and everything is ready!**

---

*Last Updated: 2025-01-21*
*Status: FULLY INTEGRATED AND AUTO-ACTIVATED*