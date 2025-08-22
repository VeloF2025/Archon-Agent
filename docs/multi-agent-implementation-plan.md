# Enhanced Multi-Agent System Implementation for Archon

## Executive Summary

This document outlines the implementation of an advanced multi-agent system that operates as an enhancement layer on top of Archon's existing architecture. The system leverages Archon's MCP server (port 8051) as the single ingress point while extending the Agents service (port 8052) with specialized SDLC agents.

## Architecture Overview

### Core Design Principles

1. **Single MCP Ingress**: All Claude/Cursor connections go through port 8051
2. **Agent Specialization**: Each agent has a focused role with specific capabilities
3. **Persistent Memory**: Supabase stores agent memory, checkpoints, and findings
4. **Safe Operations**: Destructive operations require explicit confirmation
5. **Incremental Enhancement**: No breaking changes to existing Archon functionality

### System Components

```
┌─────────────────┐
│  Claude Code/   │
│     Cursor      │
└────────┬────────┘
         │ MCP Protocol
         ▼
┌─────────────────┐
│   MCP Server    │ Port 8051
│  (Single Entry) │
└────────┬────────┘
         │ HTTP Proxy
         ▼
┌─────────────────────────────────────────┐
│         Agents Service (8052)           │
├─────────────────────────────────────────┤
│ Product │ UX │ Architect │ Builder      │
│ Tester  │ Security │ Docs │ Release     │
│ Infra   │ SRE │ Performance │ A11y      │
└─────────────────────────────────────────┘
         │
         ▼
┌─────────────────┐
│    Supabase     │
│  (Memory Store) │
└─────────────────┘
```

## Implementation Plan

### Phase 1: Foundation (Branch Setup)

```bash
# Create feature branch
git checkout -b feat/mcp-multi-agent-orchestrator

# Set up environment flags
cat >> .env << 'EOF'
# Agent Features
AGENTS_ENABLE_E2E=true
AGENTS_ENABLE_PERF=true
AGENTS_ENABLE_A11Y=true
AGENTS_ENABLE_COMPLIANCE=false
AGENTS_ENABLE_SECURITY=true

# Agent Memory Settings
AGENT_MEMORY_RETENTION_DAYS=30
AGENT_CHECKPOINT_LIMIT=100
AGENT_FINDING_LIMIT=1000
EOF
```

### Phase 2: Database Schema

Create `migration/002_agent_system.sql`:

```sql
-- Agent memory storage
CREATE TABLE IF NOT EXISTS agent_memories (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    role TEXT NOT NULL,
    key TEXT NOT NULL,
    note TEXT NOT NULL,
    embedding vector(1536),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(role, key)
);

-- Agent checkpoints for phase tracking
CREATE TABLE IF NOT EXISTS agent_checkpoints (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    role TEXT NOT NULL,
    phase TEXT NOT NULL,
    summary TEXT NOT NULL,
    context JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Agent findings (issues, recommendations, etc.)
CREATE TABLE IF NOT EXISTS agent_findings (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    role TEXT NOT NULL,
    kind TEXT NOT NULL, -- 'issue', 'recommendation', 'observation'
    severity TEXT NOT NULL, -- 'critical', 'high', 'medium', 'low', 'info'
    title TEXT NOT NULL,
    description TEXT,
    payload JSONB DEFAULT '{}',
    resolved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);

-- Agent run history
CREATE TABLE IF NOT EXISTS agent_runs (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    role TEXT NOT NULL,
    action TEXT NOT NULL,
    input JSONB NOT NULL,
    output JSONB,
    status TEXT NOT NULL, -- 'running', 'completed', 'failed'
    error TEXT,
    duration_ms INTEGER,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

-- Indexes for performance
CREATE INDEX idx_agent_memories_role_key ON agent_memories(role, key);
CREATE INDEX idx_agent_memories_created_at ON agent_memories(created_at DESC);
CREATE INDEX idx_agent_checkpoints_role_phase ON agent_checkpoints(role, phase);
CREATE INDEX idx_agent_findings_role_kind ON agent_findings(role, kind);
CREATE INDEX idx_agent_findings_severity ON agent_findings(severity);
CREATE INDEX idx_agent_runs_role_status ON agent_runs(role, status);

-- RLS policies (if needed)
ALTER TABLE agent_memories ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_checkpoints ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_findings ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_runs ENABLE ROW LEVEL SECURITY;
```

### Phase 3: Agent Service Infrastructure

#### Base Agent Class (`python/src/agents/common/base.py`)

```python
from typing import Dict, List, Optional, Any
from pydantic import BaseModel
from datetime import datetime
import asyncio
from supabase import Client
from pydanticai import Agent, RunContext

class AgentMemory(BaseModel):
    """Common memory interface for all agents"""
    role: str
    memories: Dict[str, List[str]]
    checkpoints: List[Dict[str, Any]]
    findings: List[Dict[str, Any]]

class BaseSpecializedAgent:
    """Base class for all specialized agents"""
    
    def __init__(self, role: str, supabase: Client):
        self.role = role
        self.supabase = supabase
        self.agent = Agent(
            model="openai:gpt-4-turbo-preview",
            system_prompt=self._get_system_prompt()
        )
    
    async def append_memory(self, key: str, note: str) -> None:
        """Add to agent's memory"""
        await self.supabase.table("agent_memories").upsert({
            "role": self.role,
            "key": key,
            "note": note,
            "updated_at": datetime.utcnow().isoformat()
        }).execute()
    
    async def read_memory(self, key: str, limit: int = 10) -> List[str]:
        """Read from agent's memory"""
        result = await self.supabase.table("agent_memories")\
            .select("note")\
            .eq("role", self.role)\
            .eq("key", key)\
            .order("created_at", desc=True)\
            .limit(limit)\
            .execute()
        return [r["note"] for r in result.data]
    
    async def checkpoint(self, phase: str, summary: str, context: Dict = None) -> None:
        """Save a checkpoint"""
        await self.supabase.table("agent_checkpoints").insert({
            "role": self.role,
            "phase": phase,
            "summary": summary,
            "context": context or {}
        }).execute()
    
    async def add_finding(self, kind: str, severity: str, title: str, 
                          description: str = None, payload: Dict = None) -> None:
        """Record a finding"""
        await self.supabase.table("agent_findings").insert({
            "role": self.role,
            "kind": kind,
            "severity": severity,
            "title": title,
            "description": description,
            "payload": payload or {}
        }).execute()
    
    def _get_system_prompt(self) -> str:
        """Override in subclasses"""
        return f"You are a {self.role} agent in the Archon system."
```

#### Specialized Agents

##### Product Agent (`python/src/agents/product/agent.py`)

```python
from ..common.base import BaseSpecializedAgent
from typing import Dict, List
from pydantic import BaseModel

class UserStory(BaseModel):
    title: str
    description: str
    acceptance_criteria: List[str]
    priority: int
    estimates: Dict[str, float]  # {"dev": 4, "test": 2}

class ProductAgent(BaseSpecializedAgent):
    """Handles product specifications and backlog management"""
    
    def __init__(self, supabase):
        super().__init__("product", supabase)
    
    def _get_system_prompt(self) -> str:
        return """You are a Product Manager agent specializing in:
        - Converting user requests into detailed specifications
        - Managing product backlog and priorities
        - Defining acceptance criteria
        - Estimating effort and complexity
        - Ensuring requirements are clear and testable
        """
    
    async def spec_from_issue(self, issue_text: str) -> UserStory:
        """Convert an issue/request into a detailed specification"""
        # Use PydanticAI to process
        result = await self.agent.run(
            f"Convert this into a user story: {issue_text}",
            result_type=UserStory
        )
        
        # Save to memory
        await self.append_memory("specs", result.model_dump_json())
        await self.checkpoint("spec_created", f"Created spec: {result.title}")
        
        return result
    
    async def define_acceptance_tests(self, story: UserStory) -> List[str]:
        """Generate acceptance test scenarios"""
        tests = await self.agent.run(
            f"Define BDD acceptance tests for: {story.model_dump_json()}",
            result_type=List[str]
        )
        
        await self.append_memory("acceptance_tests", str(tests))
        return tests
```

##### Architect Agent (`python/src/agents/architect/agent.py`)

```python
from ..common.base import BaseSpecializedAgent
from typing import Dict, List, Optional
from pydantic import BaseModel
from datetime import datetime

class ADR(BaseModel):
    """Architecture Decision Record"""
    number: int
    title: str
    status: str  # "proposed", "accepted", "deprecated", "superseded"
    context: str
    decision: str
    consequences: str
    alternatives: List[str]
    created_at: datetime
    updated_at: Optional[datetime]

class SolutionPlan(BaseModel):
    """Technical solution plan"""
    overview: str
    architecture: Dict[str, str]  # component -> description
    dependencies: List[str]
    risks: List[Dict[str, str]]  # {"risk": "...", "mitigation": "..."}
    implementation_order: List[str]

class ArchitectAgent(BaseSpecializedAgent):
    """Handles architectural decisions and technical planning"""
    
    def __init__(self, supabase):
        super().__init__("architect", supabase)
    
    def _get_system_prompt(self) -> str:
        return """You are a Software Architect agent specializing in:
        - Creating architecture decision records (ADRs)
        - Designing system components and interfaces
        - Evaluating technical trade-offs
        - Planning implementation strategies
        - Identifying risks and mitigation strategies
        - Ensuring scalability, security, and maintainability
        """
    
    async def plan_solution(self, requirements: str) -> SolutionPlan:
        """Create a technical solution plan"""
        plan = await self.agent.run(
            f"Create solution plan for: {requirements}",
            result_type=SolutionPlan
        )
        
        await self.checkpoint("solution_planned", plan.overview)
        
        # Record any identified risks
        for risk in plan.risks:
            await self.add_finding(
                kind="risk",
                severity="medium",
                title=risk["risk"],
                description=risk["mitigation"]
            )
        
        return plan
    
    async def create_adr(self, context: str, decision: str) -> ADR:
        """Create an Architecture Decision Record"""
        # Get next ADR number
        existing = await self.supabase.table("agent_memories")\
            .select("note")\
            .eq("role", self.role)\
            .eq("key", "adr_count")\
            .single()\
            .execute()
        
        adr_number = 1 if not existing.data else int(existing.data["note"]) + 1
        
        adr = await self.agent.run(
            f"Create ADR for context: {context}, decision: {decision}",
            result_type=ADR
        )
        adr.number = adr_number
        adr.created_at = datetime.utcnow()
        
        # Save ADR
        await self.append_memory("adr_count", str(adr_number))
        await self.append_memory(f"adr_{adr_number}", adr.model_dump_json())
        await self.checkpoint("adr_created", f"ADR-{adr_number:04d}: {adr.title}")
        
        return adr
```

##### Builder Agent (`python/src/agents/builder/agent.py`)

```python
from ..common.base import BaseSpecializedAgent
from typing import Dict, List, Optional
from pydantic import BaseModel
import difflib
import os

class CodePatch(BaseModel):
    """Represents a code change"""
    file_path: str
    original: str
    modified: str
    description: str

class BuildResult(BaseModel):
    """Result of a build operation"""
    success: bool
    files_modified: List[str]
    files_created: List[str]
    errors: List[str]
    warnings: List[str]

class BuilderAgent(BaseSpecializedAgent):
    """Handles code generation and modification"""
    
    MAX_DIFF_SIZE = 500  # Maximum lines in a single diff
    
    def __init__(self, supabase):
        super().__init__("builder", supabase)
    
    def _get_system_prompt(self) -> str:
        return """You are a Software Engineer agent specializing in:
        - Writing clean, maintainable code
        - Following project conventions and patterns
        - Implementing features based on specifications
        - Refactoring and optimizing existing code
        - Ensuring code quality and testability
        - Adding appropriate error handling
        """
    
    async def apply_patch(self, patch: CodePatch, confirm: bool = False) -> BuildResult:
        """Apply a code patch with safety checks"""
        
        # Safety check: diff size
        diff_lines = list(difflib.unified_diff(
            patch.original.splitlines(),
            patch.modified.splitlines()
        ))
        
        if len(diff_lines) > self.MAX_DIFF_SIZE and not confirm:
            await self.add_finding(
                kind="issue",
                severity="high",
                title="Large diff requires confirmation",
                description=f"Diff has {len(diff_lines)} lines, max is {self.MAX_DIFF_SIZE}"
            )
            return BuildResult(
                success=False,
                files_modified=[],
                files_created=[],
                errors=[f"Diff too large ({len(diff_lines)} lines), set confirm=true to proceed"],
                warnings=[]
            )
        
        # Safety check: destructive operations
        if self._is_destructive(patch) and not confirm:
            await self.add_finding(
                kind="issue",
                severity="critical",
                title="Destructive operation requires confirmation",
                description="Operation would delete or significantly alter code"
            )
            return BuildResult(
                success=False,
                files_modified=[],
                files_created=[],
                errors=["Destructive operation detected, set confirm=true to proceed"],
                warnings=[]
            )
        
        # Apply the patch (actual implementation would write to file)
        try:
            # ... file writing logic ...
            
            await self.checkpoint(
                "code_modified",
                f"Modified {patch.file_path}: {patch.description}"
            )
            
            return BuildResult(
                success=True,
                files_modified=[patch.file_path],
                files_created=[],
                errors=[],
                warnings=[]
            )
        except Exception as e:
            await self.add_finding(
                kind="issue",
                severity="high",
                title="Failed to apply patch",
                description=str(e),
                payload={"file": patch.file_path}
            )
            return BuildResult(
                success=False,
                files_modified=[],
                files_created=[],
                errors=[str(e)],
                warnings=[]
            )
    
    def _is_destructive(self, patch: CodePatch) -> bool:
        """Check if a patch is potentially destructive"""
        original_lines = patch.original.splitlines()
        modified_lines = patch.modified.splitlines()
        
        # Check for significant deletions
        if len(modified_lines) < len(original_lines) * 0.5:
            return True
        
        # Check for removing important patterns
        dangerous_removals = ['class ', 'def ', 'function ', 'const ', 'export ']
        for pattern in dangerous_removals:
            if pattern in patch.original and pattern not in patch.modified:
                return True
        
        return False
```

##### Security Agent (`python/src/agents/security/agent.py`)

```python
from ..common.base import BaseSpecializedAgent
from typing import Dict, List
from pydantic import BaseModel
import subprocess
import json

class SecurityScanResult(BaseModel):
    tool: str
    findings: List[Dict[str, Any]]
    summary: Dict[str, int]  # {"critical": 0, "high": 2, "medium": 5}
    passed: bool

class SecurityAgent(BaseSpecializedAgent):
    """Handles security scanning and compliance"""
    
    def __init__(self, supabase):
        super().__init__("security", supabase)
    
    def _get_system_prompt(self) -> str:
        return """You are a Security Engineer agent specializing in:
        - Static application security testing (SAST)
        - Dependency vulnerability scanning
        - Secret detection and prevention
        - Security best practices enforcement
        - Compliance checking
        - Threat modeling
        """
    
    async def semgrep_scan(self, path: str = ".") -> SecurityScanResult:
        """Run Semgrep security scan"""
        try:
            result = subprocess.run(
                ["semgrep", "--json", "--config=auto", path],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            findings = json.loads(result.stdout) if result.stdout else {"results": []}
            
            # Categorize findings
            summary = {"critical": 0, "high": 0, "medium": 0, "low": 0}
            for finding in findings.get("results", []):
                severity = finding.get("extra", {}).get("severity", "low").lower()
                summary[severity] = summary.get(severity, 0) + 1
                
                # Record each finding
                await self.add_finding(
                    kind="security_issue",
                    severity=severity,
                    title=finding.get("check_id", "Unknown"),
                    description=finding.get("message", ""),
                    payload=finding
                )
            
            passed = summary["critical"] == 0 and summary["high"] == 0
            
            await self.checkpoint(
                "security_scan_complete",
                f"Semgrep scan: {summary}"
            )
            
            return SecurityScanResult(
                tool="semgrep",
                findings=findings.get("results", []),
                summary=summary,
                passed=passed
            )
            
        except subprocess.TimeoutExpired:
            await self.add_finding(
                kind="issue",
                severity="medium",
                title="Security scan timeout",
                description="Semgrep scan exceeded 5 minute timeout"
            )
            return SecurityScanResult(
                tool="semgrep",
                findings=[],
                summary={},
                passed=False
            )
        except FileNotFoundError:
            await self.add_finding(
                kind="issue",
                severity="low",
                title="Semgrep not installed",
                description="Install with: pip install semgrep"
            )
            return SecurityScanResult(
                tool="semgrep",
                findings=[],
                summary={},
                passed=False
            )
    
    async def gitleaks_scan(self, path: str = ".") -> SecurityScanResult:
        """Run Gitleaks secret detection"""
        try:
            result = subprocess.run(
                ["gitleaks", "detect", "--source", path, "--report-format", "json"],
                capture_output=True,
                text=True,
                timeout=120
            )
            
            findings = json.loads(result.stdout) if result.stdout else []
            
            # Record any secrets found
            for secret in findings:
                await self.add_finding(
                    kind="security_issue",
                    severity="critical",
                    title=f"Secret detected: {secret.get('RuleID')}",
                    description=f"Found in {secret.get('File')}:{secret.get('StartLine')}",
                    payload=secret
                )
            
            passed = len(findings) == 0
            
            await self.checkpoint(
                "secret_scan_complete",
                f"Gitleaks found {len(findings)} secrets"
            )
            
            return SecurityScanResult(
                tool="gitleaks",
                findings=findings,
                summary={"secrets": len(findings)},
                passed=passed
            )
            
        except FileNotFoundError:
            return SecurityScanResult(
                tool="gitleaks",
                findings=[],
                summary={},
                passed=False
            )
```

### Phase 4: MCP Server Extension

#### Agent Tools Module (`python/src/mcp/modules/agent_tools.py`)

```python
from typing import Dict, Any, List
import httpx
from ..models import Tool, ToolResult

class AgentToolsModule:
    """MCP tools that proxy to the Agents service"""
    
    def __init__(self, agents_url: str = "http://archon-agents:8052"):
        self.agents_url = agents_url
        self.client = httpx.AsyncClient(timeout=30.0)
    
    def get_tools(self) -> List[Tool]:
        """Return all agent-related MCP tools"""
        return [
            # Product Agent Tools
            Tool(
                name="product.spec_from_issue",
                description="Convert an issue into a detailed user story specification",
                parameters={
                    "type": "object",
                    "properties": {
                        "issue_text": {"type": "string", "description": "The issue or requirement text"}
                    },
                    "required": ["issue_text"]
                }
            ),
            Tool(
                name="product.define_acceptance_tests",
                description="Generate acceptance test scenarios for a user story",
                parameters={
                    "type": "object",
                    "properties": {
                        "story": {"type": "object", "description": "The user story object"}
                    },
                    "required": ["story"]
                }
            ),
            
            # Architect Agent Tools
            Tool(
                name="architect.plan_solution",
                description="Create a technical solution plan for requirements",
                parameters={
                    "type": "object",
                    "properties": {
                        "requirements": {"type": "string", "description": "The requirements to plan for"}
                    },
                    "required": ["requirements"]
                }
            ),
            Tool(
                name="architect.create_adr",
                description="Create an Architecture Decision Record",
                parameters={
                    "type": "object",
                    "properties": {
                        "context": {"type": "string", "description": "The context requiring a decision"},
                        "decision": {"type": "string", "description": "The decision being made"}
                    },
                    "required": ["context", "decision"]
                }
            ),
            
            # Builder Agent Tools
            Tool(
                name="builder.apply_patch",
                description="Apply a code patch with safety checks",
                parameters={
                    "type": "object",
                    "properties": {
                        "file_path": {"type": "string", "description": "Path to the file to modify"},
                        "original": {"type": "string", "description": "Original code"},
                        "modified": {"type": "string", "description": "Modified code"},
                        "description": {"type": "string", "description": "Description of changes"},
                        "confirm": {"type": "boolean", "description": "Confirm destructive operations", "default": False}
                    },
                    "required": ["file_path", "original", "modified", "description"]
                }
            ),
            
            # Security Agent Tools
            Tool(
                name="security.semgrep_scan",
                description="Run Semgrep security scan on codebase",
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Path to scan", "default": "."}
                    }
                }
            ),
            Tool(
                name="security.gitleaks_scan",
                description="Run Gitleaks secret detection",
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Path to scan", "default": "."}
                    }
                }
            ),
            
            # Add more tools for other agents...
        ]
    
    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> ToolResult:
        """Execute an agent tool by proxying to the Agents service"""
        
        # Parse agent and action from tool name
        agent, action = tool_name.split(".", 1)
        
        # Proxy to appropriate agent endpoint
        response = await self.client.post(
            f"{self.agents_url}/{agent}/{action}",
            json=arguments
        )
        
        if response.status_code == 200:
            return ToolResult(
                success=True,
                result=response.json()
            )
        else:
            return ToolResult(
                success=False,
                error=f"Agent returned {response.status_code}: {response.text}"
            )
```

### Phase 5: Orchestrator Commands

#### Master Orchestrator (`.claude/commands/multi-agent-orchestrator.md`)

```markdown
# Multi-Agent Orchestrator Command

You are the Master Orchestrator for Archon's multi-agent system. When activated, coordinate the specialized agents to deliver complete solutions.

## Workflow

1. **Understand Request**
   - Parse user requirements
   - Identify needed agents
   - Plan execution sequence

2. **Product Phase**
   ```
   product.spec_from_issue → Convert to user story
   product.define_acceptance_tests → Generate test scenarios
   ```

3. **Architecture Phase**
   ```
   architect.plan_solution → Technical design
   architect.create_adr → Document decisions
   ```

4. **Implementation Phase**
   ```
   builder.apply_patch → Code changes
   security.semgrep_scan → Security check
   tester.run_tests → Verify functionality
   ```

5. **Documentation Phase**
   ```
   docs.update_readme → Update docs
   docs.append_changelog → Log changes
   ```

6. **Quality Gates**
   - All tests passing
   - Security scan clean
   - Documentation updated
   - Code reviewed

## Agent Coordination Rules

- **Sequential when dependent**: Architecture → Build → Test
- **Parallel when independent**: Security + Performance + A11y scans
- **Checkpoint after each phase**: Record progress in Supabase
- **Fail fast on critical issues**: Stop on security/test failures

## Memory Management

Each agent maintains its own memory:
- Recent decisions and patterns
- Common issues and solutions
- Project-specific context

Query memory before making decisions:
```
agent.read_memory(key="patterns", limit=5)
```

Save important discoveries:
```
agent.append_memory(key="patterns", note="Use factory pattern for...")
```

## Error Recovery

If an agent fails:
1. Check agent findings for issues
2. Review checkpoints for last good state
3. Retry with adjusted parameters
4. Escalate to user if blocked
```

### Phase 6: Testing & Validation

#### Integration Tests (`python/tests/test_agent_integration.py`)

```python
import pytest
from httpx import AsyncClient
import asyncio

@pytest.mark.asyncio
async def test_product_agent_spec_creation():
    """Test Product agent can create specifications"""
    async with AsyncClient(base_url="http://localhost:8052") as client:
        response = await client.post(
            "/product/spec_from_issue",
            json={"issue_text": "Add user authentication with OAuth"}
        )
        assert response.status_code == 200
        spec = response.json()
        assert "title" in spec
        assert "acceptance_criteria" in spec

@pytest.mark.asyncio
async def test_architect_agent_adr_creation():
    """Test Architect agent can create ADRs"""
    async with AsyncClient(base_url="http://localhost:8052") as client:
        response = await client.post(
            "/architect/create_adr",
            json={
                "context": "Need to choose authentication method",
                "decision": "Use OAuth 2.0 with PKCE"
            }
        )
        assert response.status_code == 200
        adr = response.json()
        assert "number" in adr
        assert "status" in adr

@pytest.mark.asyncio
async def test_builder_safety_checks():
    """Test Builder agent safety mechanisms"""
    async with AsyncClient(base_url="http://localhost:8052") as client:
        # Try large diff without confirmation
        response = await client.post(
            "/builder/apply_patch",
            json={
                "file_path": "test.py",
                "original": "x" * 1000,
                "modified": "y" * 1000,
                "description": "Large change",
                "confirm": False
            }
        )
        assert response.status_code == 200
        result = response.json()
        assert result["success"] is False
        assert "too large" in result["errors"][0].lower()

@pytest.mark.asyncio
async def test_mcp_agent_tool_integration():
    """Test MCP server can proxy to agents"""
    async with AsyncClient(base_url="http://localhost:8051") as client:
        response = await client.post(
            "/execute",
            json={
                "tool": "product.spec_from_issue",
                "arguments": {"issue_text": "Test issue"}
            }
        )
        assert response.status_code == 200
```

## Benefits of This Implementation

### 1. **Improved Code Quality**
- Automated security scanning catches vulnerabilities early
- Consistent architecture decisions through ADRs
- Comprehensive testing at multiple levels

### 2. **Enhanced Security**
- Gitleaks prevents secret leaks
- Semgrep identifies security anti-patterns
- Destructive operations require explicit confirmation

### 3. **Better Processes**
- Clear phase transitions with checkpoints
- Persistent memory enables learning
- Traceable decision history

### 4. **Scalable Architecture**
- Each agent is independently scalable
- Memory persists across sessions
- Parallel execution where possible

### 5. **Developer Experience**
- Single MCP connection point
- Clear tool naming convention
- Comprehensive error messages

## Implementation Timeline

- **Week 1**: Foundation & Database Schema
- **Week 2**: Core Agents (Product, Architect, Builder)
- **Week 3**: Quality Agents (Tester, Security, Docs)
- **Week 4**: MCP Integration & Orchestrator
- **Week 5**: Testing & Refinement

## Success Metrics

- **Code Quality**: 0 critical security findings, >90% test coverage
- **Development Speed**: 30% faster feature delivery
- **Process Compliance**: 100% ADR coverage for architectural decisions
- **Security**: 0 secrets in repository, all dependencies audited
- **Documentation**: 100% of public APIs documented

## Conclusion

This multi-agent system enhances Archon by adding specialized expertise at each phase of development while maintaining the simplicity of a single MCP connection. The system improves code quality, security, and development processes through intelligent automation and persistent learning.