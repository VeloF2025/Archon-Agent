"""
Enhanced Agent Tools Module for Archon MCP Server
Provides RAG, Knowledge Graph, and specialized agent tools via MCP
"""

from typing import Dict, Any, List, Optional
import httpx
import asyncio
from ..tool_models import Tool, ToolResult

class EnhancedAgentToolsModule:
    """Enhanced MCP tools that integrate RAG, KG, and specialized agents"""
    
    def __init__(self, 
                 agents_url: str = "http://archon-agents:8052",
                 rag_url: str = "http://crawl4ai-rag:8053",
                 graphiti_url: str = "http://graphiti:8054"):
        self.agents_url = agents_url
        self.rag_url = rag_url
        self.graphiti_url = graphiti_url
        self.client = httpx.AsyncClient(timeout=60.0)
    
    def get_tools(self) -> List[Tool]:
        """Return all enhanced agent MCP tools for Archon"""
        return [
            # RAG & Knowledge Graph Tools
            Tool(
                name="rag.intelligent_query",
                description="Perform intelligent RAG query with automatic routing",
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "The query to search for"},
                        "route": {"type": "string", "enum": ["auto", "vector", "graph", "hybrid"], "default": "auto"},
                        "match_count": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20},
                        "use_reranking": {"type": "boolean", "default": True}
                    },
                    "required": ["query"]
                }
            ),
            Tool(
                name="rag.search_code_examples",
                description="Search for code examples and implementation patterns",
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "What to search for"},
                        "language": {"type": "string", "default": "python", "enum": ["python", "typescript", "javascript", "any"]},
                        "match_count": {"type": "integer", "default": 3, "minimum": 1, "maximum": 10},
                        "include_context": {"type": "boolean", "default": True}
                    },
                    "required": ["query"]
                }
            ),
            Tool(
                name="kg.validate_code",
                description="Validate generated code against repository knowledge graph",
                parameters={
                    "type": "object",
                    "properties": {
                        "file_path": {"type": "string", "description": "Path to the file being validated"},
                        "code": {"type": "string", "description": "Code to validate"},
                        "repo_graph_id": {"type": "string", "description": "Repository graph ID for validation"}
                    },
                    "required": ["file_path", "code"]
                }
            ),
            Tool(
                name="kg.parse_repository",
                description="Parse a repository into knowledge graph",
                parameters={
                    "type": "object",
                    "properties": {
                        "repo_url": {"type": "string", "description": "GitHub repository URL"},
                        "branch": {"type": "string", "default": "main"},
                        "max_depth": {"type": "integer", "default": 3, "minimum": 1, "maximum": 5}
                    },
                    "required": ["repo_url"]
                }
            ),
            
            # Enhanced Product Agent Tools
            Tool(
                name="product.spec_from_issue",
                description="Convert issue/requirement into detailed user story with RAG context",
                parameters={
                    "type": "object",
                    "properties": {
                        "issue_text": {"type": "string", "description": "The issue or requirement text"},
                        "include_similar_features": {"type": "boolean", "default": True},
                        "priority_level": {"type": "integer", "default": 1, "minimum": 1, "maximum": 5}
                    },
                    "required": ["issue_text"]
                }
            ),
            Tool(
                name="product.generate_acceptance_tests",
                description="Generate BDD acceptance test scenarios for a user story",
                parameters={
                    "type": "object",
                    "properties": {
                        "user_story": {"type": "object", "description": "User story object with title, description, criteria"},
                        "test_framework": {"type": "string", "default": "pytest", "enum": ["pytest", "jest", "playwright"]},
                        "include_edge_cases": {"type": "boolean", "default": True}
                    },
                    "required": ["user_story"]
                }
            ),
            
            # Enhanced Architect Agent Tools
            Tool(
                name="architect.plan_solution",
                description="Create technical solution plan with architectural context",
                parameters={
                    "type": "object",
                    "properties": {
                        "requirements": {"type": "string", "description": "Requirements to plan for"},
                        "existing_architecture": {"type": "string", "description": "Current architecture context"},
                        "constraints": {"type": "array", "items": {"type": "string"}, "default": []},
                        "include_alternatives": {"type": "boolean", "default": True}
                    },
                    "required": ["requirements"]
                }
            ),
            Tool(
                name="architect.create_adr",
                description="Create Architecture Decision Record with context",
                parameters={
                    "type": "object",
                    "properties": {
                        "context": {"type": "string", "description": "Context requiring a decision"},
                        "decision": {"type": "string", "description": "The decision being made"},
                        "alternatives": {"type": "array", "items": {"type": "string"}, "default": []},
                        "consequences": {"type": "string", "description": "Expected consequences"}
                    },
                    "required": ["context", "decision"]
                }
            ),
            
            # Enhanced Builder Agent Tools
            Tool(
                name="builder.apply_patch_validated",
                description="Apply code patch with hallucination checking and validation",
                parameters={
                    "type": "object",
                    "properties": {
                        "file_path": {"type": "string", "description": "Path to file to modify"},
                        "original": {"type": "string", "description": "Original code content"},
                        "modified": {"type": "string", "description": "Modified code content"},
                        "description": {"type": "string", "description": "Description of changes"},
                        "validate_against_kg": {"type": "boolean", "default": True},
                        "confirm_destructive": {"type": "boolean", "default": False}
                    },
                    "required": ["file_path", "original", "modified", "description"]
                }
            ),
            Tool(
                name="builder.generate_code_with_context",
                description="Generate code with RAG context and validation",
                parameters={
                    "type": "object",
                    "properties": {
                        "specification": {"type": "string", "description": "What to implement"},
                        "file_path": {"type": "string", "description": "Target file path"},
                        "existing_patterns": {"type": "boolean", "default": True, "description": "Use existing code patterns"},
                        "framework": {"type": "string", "description": "Framework or library context"}
                    },
                    "required": ["specification", "file_path"]
                }
            ),
            
            # Security Agent Tools
            Tool(
                name="security.scan_with_context",
                description="Run security scans with knowledge graph context",
                parameters={
                    "type": "object",
                    "properties": {
                        "scan_types": {"type": "array", "items": {"type": "string", "enum": ["semgrep", "gitleaks", "bandit", "safety"]}, "default": ["semgrep", "gitleaks"]},
                        "path": {"type": "string", "default": "."},
                        "include_dependencies": {"type": "boolean", "default": True},
                        "severity_threshold": {"type": "string", "enum": ["low", "medium", "high", "critical"], "default": "medium"}
                    }
                }
            ),
            
            # Testing Agent Tools  
            Tool(
                name="tester.run_intelligent_tests",
                description="Run tests with intelligent selection and parallel execution",
                parameters={
                    "type": "object",
                    "properties": {
                        "test_types": {"type": "array", "items": {"type": "string", "enum": ["unit", "integration", "e2e", "security"]}, "default": ["unit", "integration"]},
                        "changed_files": {"type": "array", "items": {"type": "string"}, "default": []},
                        "parallel_execution": {"type": "boolean", "default": True},
                        "coverage_threshold": {"type": "number", "default": 80, "minimum": 0, "maximum": 100}
                    }
                }
            ),
            
            # Documentation Agent Tools
            Tool(
                name="docs.update_with_context",
                description="Update documentation with intelligent context awareness",
                parameters={
                    "type": "object",
                    "properties": {
                        "doc_types": {"type": "array", "items": {"type": "string", "enum": ["readme", "api", "changelog", "adr"]}, "default": ["readme"]},
                        "changes_description": {"type": "string", "description": "Description of changes to document"},
                        "include_examples": {"type": "boolean", "default": True},
                        "auto_generate_api_docs": {"type": "boolean", "default": True}
                    },
                    "required": ["changes_description"]
                }
            ),
            
            # Graph Memory Tools
            Tool(
                name="memory.save_agent_memory",
                description="Save structured memory to agent's graph memory",
                parameters={
                    "type": "object",
                    "properties": {
                        "agent_role": {"type": "string", "description": "Agent role (product, architect, builder, etc.)"},
                        "entity_type": {"type": "string", "description": "Type of entity (decision, pattern, issue, etc.)"},
                        "entity_data": {"type": "object", "description": "Entity data to store"},
                        "relations": {"type": "array", "items": {"type": "object"}, "default": []},
                        "metadata": {"type": "object", "default": {}}
                    },
                    "required": ["agent_role", "entity_type", "entity_data"]
                }
            ),
            Tool(
                name="memory.query_agent_memory",
                description="Query agent's graph memory for context",
                parameters={
                    "type": "object",
                    "properties": {
                        "agent_role": {"type": "string", "description": "Agent role to query"},
                        "query": {"type": "string", "description": "Memory query"},
                        "entity_types": {"type": "array", "items": {"type": "string"}, "default": []},
                        "limit": {"type": "integer", "default": 10, "minimum": 1, "maximum": 50},
                        "include_relations": {"type": "boolean", "default": True}
                    },
                    "required": ["agent_role", "query"]
                }
            ),
            
            # Parallel Execution Tools
            Tool(
                name="parallel.execute_agent_tasks",
                description="Execute multiple agent tasks in parallel with dependency management",
                parameters={
                    "type": "object",
                    "properties": {
                        "tasks": {"type": "array", "items": {"type": "object"}, "description": "Array of task objects with agent, action, and parameters"},
                        "execution_group": {"type": "string", "description": "Group ID for tracking"},
                        "max_workers": {"type": "integer", "default": 3, "minimum": 1, "maximum": 10},
                        "fail_fast": {"type": "boolean", "default": True, "description": "Stop on first critical failure"}
                    },
                    "required": ["tasks", "execution_group"]
                }
            ),
            
            # Auto-Accept Learning Tools
            Tool(
                name="automation.record_approval",
                description="Record user approval decision for learning automation patterns",
                parameters={
                    "type": "object",
                    "properties": {
                        "action_category": {"type": "string", "enum": ["file_read", "file_write", "file_edit", "file_create", "file_delete", "code_execution", "bash_command", "git_operation", "api_call", "test_execution"]},
                        "action_details": {"type": "object", "description": "Details of the action (file_path, command, etc.)"},
                        "decision": {"type": "string", "enum": ["approved", "rejected", "modified"], "description": "User's decision"},
                        "user_id": {"type": "string", "default": "default"},
                        "session_id": {"type": "string", "description": "Optional session identifier"}
                    },
                    "required": ["action_category", "action_details", "decision"]
                }
            ),
            Tool(
                name="automation.predict_approval",
                description="Predict whether an action would be auto-approved based on learned patterns",
                parameters={
                    "type": "object",
                    "properties": {
                        "action_category": {"type": "string", "enum": ["file_read", "file_write", "file_edit", "file_create", "file_delete", "code_execution", "bash_command", "git_operation", "api_call", "test_execution"]},
                        "action_details": {"type": "object", "description": "Details of the action to check"},
                        "context": {"type": "object", "description": "Optional context for better prediction", "default": {}}
                    },
                    "required": ["action_category", "action_details"]
                }
            ),
            Tool(
                name="automation.get_approval_patterns",
                description="Get learned approval patterns for Claude to follow",
                parameters={
                    "type": "object",
                    "properties": {
                        "confidence_threshold": {"type": "number", "default": 0.8, "minimum": 0.0, "maximum": 1.0},
                        "include_policies": {"type": "boolean", "default": True},
                        "export_format": {"type": "string", "enum": ["json", "rules", "claude"], "default": "claude"}
                    }
                }
            ),
            Tool(
                name="automation.get_report",
                description="Get automation effectiveness report",
                parameters={
                    "type": "object",
                    "properties": {
                        "time_period_days": {"type": "integer", "default": 7, "minimum": 1, "maximum": 90},
                        "include_recommendations": {"type": "boolean", "default": True}
                    }
                }
            ),
            Tool(
                name="automation.create_policy",
                description="Create or update auto-approval policy for a pattern",
                parameters={
                    "type": "object",
                    "properties": {
                        "action_category": {"type": "string", "enum": ["file_read", "file_write", "file_edit", "file_create", "code_execution", "bash_command", "git_operation", "api_call", "test_execution"]},
                        "pattern_details": {"type": "object", "description": "Pattern details (file_pattern, command_pattern, etc.)"},
                        "enabled": {"type": "boolean", "default": True},
                        "min_confidence": {"type": "number", "default": 0.9, "minimum": 0.5, "maximum": 1.0},
                        "constraints": {"type": "object", "description": "Additional constraints for the policy", "default": {}}
                    },
                    "required": ["action_category", "pattern_details"]
                }
            )
        ]
    
    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> ToolResult:
        """Execute enhanced agent tools with intelligent routing"""
        
        try:
            # Parse tool category and action
            if '.' not in tool_name:
                return ToolResult(
                    success=False,
                    error=f"Invalid tool name format: {tool_name}. Expected 'category.action'"
                )
            
            category, action = tool_name.split('.', 1)
            
            # Route to appropriate handler
            if category == "rag":
                return await self._handle_rag_tools(action, arguments)
            elif category == "kg":
                return await self._handle_kg_tools(action, arguments)
            elif category == "memory":
                return await self._handle_memory_tools(action, arguments)
            elif category == "parallel":
                return await self._handle_parallel_tools(action, arguments)
            elif category == "automation":
                return await self._handle_automation_tools(action, arguments)
            elif category in ["product", "architect", "builder", "security", "tester", "docs"]:
                return await self._handle_agent_tools(category, action, arguments)
            else:
                return ToolResult(
                    success=False,
                    error=f"Unknown tool category: {category}"
                )
        
        except Exception as e:
            return ToolResult(
                success=False,
                error=f"Tool execution failed: {str(e)}"
            )
    
    async def _handle_rag_tools(self, action: str, arguments: Dict[str, Any]) -> ToolResult:
        """Handle RAG-related tools"""
        
        if action == "intelligent_query":
            # Import router for intelligent routing
            from ...agents.common.rag_router import RAGRouter
            
            query = arguments["query"]
            route = arguments.get("route", "auto")
            
            # Auto-route if requested
            if route == "auto":
                routing_decision = RAGRouter.route_query(query)
                route = routing_decision.query_type.value
            
            # Execute based on route
            if route in ["vector", "hybrid"]:
                response = await self.client.post(
                    f"{self.rag_url}/perform_rag_query",
                    json={
                        "query": query,
                        "match_count": arguments.get("match_count", 5),
                        "use_reranking": arguments.get("use_reranking", True)
                    }
                )
            elif route == "graph":
                response = await self.client.post(
                    f"{self.rag_url}/kg/query_knowledge_graph",
                    json={"query": query}
                )
            
            if response.status_code == 200:
                return ToolResult(success=True, result=response.json())
            else:
                return ToolResult(success=False, error=f"RAG query failed: {response.text}")
        
        elif action == "search_code_examples":
            response = await self.client.post(
                f"{self.rag_url}/search_code_examples",
                json=arguments
            )
            
            if response.status_code == 200:
                return ToolResult(success=True, result=response.json())
            else:
                return ToolResult(success=False, error=f"Code search failed: {response.text}")
        
        return ToolResult(success=False, error=f"Unknown RAG action: {action}")
    
    async def _handle_kg_tools(self, action: str, arguments: Dict[str, Any]) -> ToolResult:
        """Handle Knowledge Graph tools"""
        
        if action == "validate_code":
            # Use local hallucination checker
            from ...agents.common.hallucination_checker import HallucinationChecker
            
            checker = HallucinationChecker(self.rag_url)
            result = await checker.check_code(
                arguments["file_path"],
                arguments["code"],
                arguments.get("repo_graph_id")
            )
            
            return ToolResult(
                success=result.passed,
                result={
                    "passed": result.passed,
                    "issues": [issue.__dict__ for issue in result.issues],
                    "graph_validated": result.graph_validated,
                    "execution_time_ms": result.execution_time_ms
                }
            )
        
        elif action == "parse_repository":
            response = await self.client.post(
                f"{self.rag_url}/kg/parse_github_repository",
                json=arguments
            )
            
            if response.status_code == 200:
                return ToolResult(success=True, result=response.json())
            else:
                return ToolResult(success=False, error=f"Repository parsing failed: {response.text}")
        
        return ToolResult(success=False, error=f"Unknown KG action: {action}")
    
    async def _handle_memory_tools(self, action: str, arguments: Dict[str, Any]) -> ToolResult:
        """Handle graph memory tools"""
        
        endpoint = f"{self.graphiti_url}/{action}"
        response = await self.client.post(endpoint, json=arguments)
        
        if response.status_code == 200:
            return ToolResult(success=True, result=response.json())
        else:
            return ToolResult(success=False, error=f"Memory operation failed: {response.text}")
    
    async def _handle_parallel_tools(self, action: str, arguments: Dict[str, Any]) -> ToolResult:
        """Handle parallel execution tools"""
        
        if action == "execute_agent_tasks":
            # Execute tasks in parallel via agents service
            response = await self.client.post(
                f"{self.agents_url}/parallel/execute",
                json=arguments
            )
            
            if response.status_code == 200:
                return ToolResult(success=True, result=response.json())
            else:
                return ToolResult(success=False, error=f"Parallel execution failed: {response.text}")
        
        return ToolResult(success=False, error=f"Unknown parallel action: {action}")
    
    async def _handle_agent_tools(self, agent: str, action: str, arguments: Dict[str, Any]) -> ToolResult:
        """Handle specialized agent tools"""
        
        # Route to specific agent endpoint
        endpoint = f"{self.agents_url}/{agent}/{action}"
        response = await self.client.post(endpoint, json=arguments)
        
        if response.status_code == 200:
            return ToolResult(success=True, result=response.json())
        else:
            return ToolResult(success=False, error=f"Agent {agent} action {action} failed: {response.text}")
    
    async def _handle_automation_tools(self, action: str, arguments: Dict[str, Any]) -> ToolResult:
        """Handle auto-accept learning and automation tools"""
        
        from ...agents.automation.auto_accept_learning_agent import (
            AutoAcceptLearningAgent,
            ActionCategory,
            ApprovalDecision
        )
        
        # Initialize learning agent
        agent = AutoAcceptLearningAgent(project_id="archon")
        
        try:
            if action == "record_approval":
                # Record approval decision
                await agent.record_approval_decision(
                    action_category=ActionCategory[arguments["action_category"].upper()],
                    action_details=arguments["action_details"],
                    decision=ApprovalDecision[arguments["decision"].upper()],
                    user_id=arguments.get("user_id", "default"),
                    session_id=arguments.get("session_id")
                )
                return ToolResult(
                    success=True,
                    result={"message": "Approval decision recorded for learning"}
                )
            
            elif action == "predict_approval":
                # Predict approval for action
                decision, confidence, reason = await agent.predict_approval(
                    action_category=ActionCategory[arguments["action_category"].upper()],
                    action_details=arguments["action_details"],
                    context=arguments.get("context", {})
                )
                return ToolResult(
                    success=True,
                    result={
                        "decision": decision.value,
                        "confidence": confidence,
                        "reason": reason,
                        "auto_approve": decision == ApprovalDecision.AUTO_APPROVED
                    }
                )
            
            elif action == "get_approval_patterns":
                # Export patterns for Claude
                patterns = await agent.export_patterns_for_claude()
                
                # Filter by confidence if requested
                threshold = arguments.get("confidence_threshold", 0.8)
                filtered_patterns = [
                    p for p in patterns["learned_patterns"]
                    if p["confidence"] >= threshold
                ]
                
                export_format = arguments.get("export_format", "claude")
                if export_format == "claude":
                    # Format for Claude to understand
                    result = {
                        "auto_approve_patterns": filtered_patterns,
                        "active_policies": patterns["auto_approval_policies"],
                        "never_auto_approve": patterns["risk_assessments"]["never_auto_approve"],
                        "instructions": "Use these patterns to predict which actions can be auto-approved"
                    }
                else:
                    result = patterns
                
                return ToolResult(success=True, result=result)
            
            elif action == "get_report":
                # Get automation report
                report = await agent.get_automation_report(
                    time_period_days=arguments.get("time_period_days", 7)
                )
                return ToolResult(
                    success=True,
                    result={
                        "total_actions": report.total_actions,
                        "auto_approved": report.auto_approved,
                        "automation_rate": report.automation_rate,
                        "time_saved_seconds": report.time_saved_seconds,
                        "top_patterns": [
                            {"category": p[0].category.value, "confidence": p[1]}
                            for p in report.top_patterns[:5]
                        ],
                        "recommendations": report.recommendations if arguments.get("include_recommendations", True) else []
                    }
                )
            
            elif action == "create_policy":
                # Create auto-approval policy
                from ...agents.automation.auto_accept_learning_agent import ActionPattern, RiskLevel
                
                pattern = ActionPattern(
                    category=ActionCategory[arguments["action_category"].upper()],
                    action_signature="manual_policy",
                    **arguments["pattern_details"]
                )
                
                policy = await agent.create_auto_approval_policy(
                    pattern=pattern,
                    custom_constraints=arguments.get("constraints", {})
                )
                
                return ToolResult(
                    success=True,
                    result={
                        "policy_created": True,
                        "enabled": policy.enabled,
                        "min_confidence": policy.min_confidence_threshold,
                        "constraints": policy.additional_constraints
                    }
                )
            
            else:
                return ToolResult(
                    success=False,
                    error=f"Unknown automation action: {action}"
                )
                
        except Exception as e:
            return ToolResult(
                success=False,
                error=f"Automation tool failed: {str(e)}"
            )
    
    async def close(self):
        """Clean up HTTP client"""
        await self.client.aclose()