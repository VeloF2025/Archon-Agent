"""
Agent System Initialization for Archon

This module ensures all enhanced agents and systems are properly initialized
when Archon is activated. It handles:
- Agent registration
- Context manager setup
- Workflow system initialization
- MCP tool registration
- Knowledge graph connections
"""

import asyncio
import logging
import os
from typing import Dict, Any, List
from pathlib import Path

logger = logging.getLogger(__name__)


class AgentSystemInitializer:
    """Initializes and configures all agent systems for Archon."""
    
    def __init__(self, project_id: str = "archon"):
        self.project_id = project_id
        self.initialized_agents = {}
        self.initialized_systems = {}
        self.initialization_status = {
            "agents": False,
            "context_manager": False,
            "workflow_system": False,
            "orchestrator": False,
            "knowledge_graph": False,
            "mcp_tools": False
        }
        
    async def initialize_all(self) -> Dict[str, Any]:
        """Initialize all agent systems in the correct order."""
        
        logger.info("🚀 Starting Archon Agent System initialization...")
        
        try:
            # 1. Initialize Knowledge Graph connection (if Neo4j is available)
            await self._initialize_knowledge_graph()
            
            # 2. Initialize Context Manager (Agent-OS inspired)
            await self._initialize_context_manager()
            
            # 3. Initialize Core Agents
            await self._initialize_core_agents()
            
            # 4. Initialize Workflow System
            await self._initialize_workflow_system()
            
            # 5. Initialize Orchestrator
            await self._initialize_orchestrator()
            
            # 6. Verify MCP Tools are registered
            await self._verify_mcp_tools()
            
            # 7. Run startup checks
            await self._run_startup_checks()
            
            logger.info("✅ Agent System initialization complete!")
            
            return {
                "status": "success",
                "initialized": self.initialization_status,
                "agents": list(self.initialized_agents.keys()),
                "systems": list(self.initialized_systems.keys())
            }
            
        except Exception as e:
            logger.error(f"❌ Agent System initialization failed: {e}")
            return {
                "status": "failed",
                "error": str(e),
                "initialized": self.initialization_status
            }
    
    async def _initialize_knowledge_graph(self):
        """Initialize knowledge graph connection if Neo4j is configured."""
        try:
            neo4j_uri = os.getenv("NEO4J_URI")
            if neo4j_uri:
                from ..agents.knowledge_graph.neo4j_integration import Neo4jKnowledgeGraph
                
                kg = Neo4jKnowledgeGraph(
                    uri=neo4j_uri,
                    username=os.getenv("NEO4J_USER", "neo4j"),
                    password=os.getenv("NEO4J_PASSWORD", "archon-kg-2024")
                )
                
                await kg.connect()
                self.initialized_systems["knowledge_graph"] = kg
                self.initialization_status["knowledge_graph"] = True
                logger.info("✓ Knowledge Graph connected")
            else:
                logger.info("⚠ Knowledge Graph skipped - Neo4j not configured")
                
        except Exception as e:
            logger.warning(f"⚠ Knowledge Graph initialization failed: {e}")
    
    async def _initialize_context_manager(self):
        """Initialize the Context Manager Agent with deduplication."""
        try:
            from .context.context_manager_agent import ContextManagerAgent
            
            context_manager = ContextManagerAgent()
            
            self.initialized_agents["context_manager"] = context_manager
            self.initialization_status["context_manager"] = True
            logger.info("✓ Context Manager Agent initialized (Agent-OS patterns)")
            
        except Exception as e:
            logger.error(f"❌ Context Manager initialization failed: {e}")
            # Don't raise - allow other systems to initialize
    
    async def _initialize_core_agents(self):
        """Initialize all comprehensive agents."""
        
        agents_to_initialize = [
            ("product", "ComprehensiveProductAgent"),
            ("builder", "ComprehensiveBuilderAgent"),
            ("security", "ComprehensiveSecurityAgent"),
            ("testing", "ComprehensiveTestingAgent"),
            ("ux", "ComprehensiveUXAgent"),
            ("architect", "EnhancedArchitectAgent"),
            ("automation", "AutoAcceptLearningAgent")
        ]
        
        for agent_name, class_name in agents_to_initialize:
            try:
                # Dynamic import
                if agent_name == "product":
                    from .product.comprehensive_product_agent import ComprehensiveProductAgent
                    agent_class = ComprehensiveProductAgent
                elif agent_name == "builder":
                    from .builder.comprehensive_builder_agent import ComprehensiveBuilderAgent
                    agent_class = ComprehensiveBuilderAgent
                elif agent_name == "security":
                    from .security.comprehensive_security_agent import ComprehensiveSecurityAgent
                    agent_class = ComprehensiveSecurityAgent
                elif agent_name == "testing":
                    from .testing.comprehensive_testing_agent import ComprehensiveTestingAgent
                    agent_class = ComprehensiveTestingAgent
                elif agent_name == "ux":
                    from .ux.comprehensive_ux_agent import ComprehensiveUXAgent
                    agent_class = ComprehensiveUXAgent
                elif agent_name == "architect":
                    from .architect.enhanced_architect import EnhancedArchitectAgent
                    agent_class = EnhancedArchitectAgent
                elif agent_name == "automation":
                    from .automation.auto_accept_learning_agent import AutoAcceptLearningAgent
                    agent_class = AutoAcceptLearningAgent
                else:
                    continue
                
                # Initialize agent
                agent = agent_class()
                self.initialized_agents[agent_name] = agent
                logger.info(f"✓ {class_name} initialized")
                
            except Exception as e:
                logger.warning(f"⚠ Failed to initialize {agent_name}: {e}")
        
        self.initialization_status["agents"] = len(self.initialized_agents) > 0
    
    async def _initialize_workflow_system(self):
        """Initialize the Structured Workflow System."""
        try:
            from .workflows.structured_workflow_system import StructuredWorkflowSystem
            
            workflow_system = StructuredWorkflowSystem()
            
            self.initialized_systems["workflow_system"] = workflow_system
            self.initialization_status["workflow_system"] = True
            logger.info("✓ Structured Workflow System initialized")
            
            # List available workflows
            workflows = await workflow_system.list_available_workflows()
            logger.info(f"  Available workflows: {', '.join(workflows)}")
            
        except Exception as e:
            logger.error(f"❌ Workflow System initialization failed: {e}")
            # Don't raise - allow other systems to initialize
    
    async def _initialize_orchestrator(self):
        """Initialize the LangGraph Orchestrator with pre/post flight checks."""
        try:
            from .orchestrator.langgraph_orchestrator import LangGraphOrchestrator
            
            orchestrator = LangGraphOrchestrator()
            
            self.initialized_systems["orchestrator"] = orchestrator
            self.initialization_status["orchestrator"] = True
            logger.info("✓ LangGraph Orchestrator initialized (with pre/post-flight checks)")
            
        except Exception as e:
            logger.error(f"❌ Orchestrator initialization failed: {e}")
            # Don't raise - allow other systems to initialize
    
    async def _verify_mcp_tools(self):
        """Verify that MCP tools are properly registered."""
        try:
            # Check if enhanced agent tools module is available
            from ..mcp.modules.enhanced_agent_tools import EnhancedAgentToolsModule
            
            tools_module = EnhancedAgentToolsModule()
            tools = tools_module.get_tools()
            
            tool_categories = set()
            for tool in tools:
                if '.' in tool.name:
                    category = tool.name.split('.')[0]
                    tool_categories.add(category)
            
            self.initialization_status["mcp_tools"] = len(tools) > 0
            logger.info(f"✓ MCP Tools verified: {len(tools)} tools in categories: {', '.join(tool_categories)}")
            
        except Exception as e:
            logger.warning(f"⚠ MCP Tools verification failed: {e}")
    
    async def _run_startup_checks(self):
        """Run startup checks to ensure system is ready."""
        
        checks_passed = []
        checks_failed = []
        
        # Check 1: Context Manager is operational
        if "context_manager" in self.initialized_agents:
            try:
                context_manager = self.initialized_agents["context_manager"]
                # Simple check - just verify the agent exists and has required methods
                if hasattr(context_manager, 'run'):
                    checks_passed.append("Context Manager operational")
                else:
                    checks_failed.append("Context Manager missing required methods")
            except Exception as e:
                checks_failed.append(f"Context Manager check: {e}")
        
        # Check 2: At least 5 agents initialized
        if len(self.initialized_agents) >= 5:
            checks_passed.append(f"{len(self.initialized_agents)} agents ready")
        else:
            checks_failed.append(f"Only {len(self.initialized_agents)} agents initialized (expected 5+)")
        
        # Check 3: Workflow system has templates
        if "workflow_system" in self.initialized_systems:
            try:
                workflow_system = self.initialized_systems["workflow_system"]
                workflows = await workflow_system.list_available_workflows()
                if workflows:
                    checks_passed.append(f"{len(workflows)} workflow templates available")
                else:
                    checks_failed.append("No workflow templates available")
            except Exception as e:
                checks_failed.append(f"Workflow check: {e}")
        
        # Report results
        logger.info(f"🔍 Startup checks: {len(checks_passed)} passed, {len(checks_failed)} failed")
        for check in checks_passed:
            logger.info(f"  ✓ {check}")
        for check in checks_failed:
            logger.warning(f"  ✗ {check}")
        
        return len(checks_failed) == 0
    
    def get_status(self) -> Dict[str, Any]:
        """Get current initialization status."""
        # Core systems required for ready status (knowledge_graph is optional)
        core_systems = ["agents", "context_manager", "workflow_system", "orchestrator", "mcp_tools"]
        core_ready = all(self.initialization_status.get(system, False) for system in core_systems)
        
        return {
            "project_id": self.project_id,
            "initialization_status": self.initialization_status,
            "agents_initialized": list(self.initialized_agents.keys()),
            "systems_initialized": list(self.initialized_systems.keys()),
            "ready": core_ready
        }


# Global initializer instance
_global_initializer = None


async def ensure_agents_initialized(project_id: str = "archon") -> AgentSystemInitializer:
    """Ensure all agents are initialized when Archon is activated."""
    
    global _global_initializer
    
    if _global_initializer is None:
        logger.info("🎯 First-time agent system initialization for Archon")
        _global_initializer = AgentSystemInitializer(project_id)
        await _global_initializer.initialize_all()
    
    return _global_initializer


def get_agent_system_status() -> Dict[str, Any]:
    """Get the current status of the agent system."""
    
    if _global_initializer is None:
        return {
            "status": "not_initialized",
            "message": "Agent system not yet initialized. Call ensure_agents_initialized() first."
        }
    
    return _global_initializer.get_status()


# Auto-initialize on import if running as main service
if __name__ == "__main__":
    asyncio.run(ensure_agents_initialized())