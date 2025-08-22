"""
Agent OS Commands Integration
Direct implementation of Agent OS workflow commands for Archon
"""

import os
import logging
from typing import Dict, Any, Optional
from pathlib import Path

from ..workflows.spec_driven_workflow import (
    SpecDrivenWorkflowAgent, 
    SpecDrivenDependencies, 
    WorkflowPhase
)

logger = logging.getLogger(__name__)


class AgentOSCommands:
    """
    Agent OS Commands integration for Archon.
    
    Provides direct command execution following Agent OS patterns:
    - analyze-product: Analyze existing codebase 
    - create-spec: Generate technical specifications
    - create-tasks: Break down into actionable tasks
    - execute-tasks: Coordinate agent execution
    - complete-tasks: Validate and finalize
    """
    
    def __init__(self, project_id: str = "archon", project_path: str = "."):
        self.project_id = project_id
        self.project_path = project_path
        self.workflow_agent = SpecDrivenWorkflowAgent()
        self.workflow_state = {}
    
    async def analyze_product(self, user_requirements: str = "") -> Dict[str, Any]:
        """
        Analyze existing codebase and project structure.
        
        Equivalent to: @.agent-os/instructions/core/analyze-product.md
        """
        logger.info(f"🔍 [PROJECT: {self.project_id}] [AGENT: context] Starting product analysis")
        logger.info(f"📋 [PROJECT: {self.project_id}] Requirements: {user_requirements[:100]}")
        
        deps = SpecDrivenDependencies(
            project_id=self.project_id,
            project_path=self.project_path,
            workflow_phase=WorkflowPhase.ANALYZE_PROJECT
        )
        
        prompt = user_requirements or "Analyze current codebase and project structure"
        result = await self.workflow_agent.run(prompt, deps)
        
        if result.success:
            self.workflow_state['analysis'] = result.data
            logger.info(f"✅ [PROJECT: {self.project_id}] [AGENT: context] Product analysis completed successfully")
        else:
            logger.error(f"❌ [PROJECT: {self.project_id}] [AGENT: context] Product analysis failed: {result.message}")
        
        return {
            "success": result.success,
            "phase": "analyze-product",
            "message": result.message,
            "data": result.data,
            "next_command": "create-spec" if result.success else None
        }
    
    async def create_spec(self, feature_description: str) -> Dict[str, Any]:
        """
        Create detailed technical specification for a feature.
        
        Equivalent to: @.agent-os/instructions/core/create-spec.md
        """
        logger.info(f"📋 [PROJECT: {self.project_id}] [AGENT: architect] Creating specification for: {feature_description}")
        
        # Ensure we have project analysis first
        if 'analysis' not in self.workflow_state:
            logger.warning("No project analysis found. Running analyze-product first.")
            await self.analyze_product()
        
        deps = SpecDrivenDependencies(
            project_id=self.project_id,
            project_path=self.project_path,
            workflow_phase=WorkflowPhase.CREATE_SPEC
        )
        
        result = await self.workflow_agent.run(feature_description, deps)
        
        if result.success:
            self.workflow_state['specification'] = result.data
            logger.info(f"✅ [PROJECT: {self.project_id}] [AGENT: architect] Technical specification created successfully")
        else:
            logger.error(f"❌ [PROJECT: {self.project_id}] [AGENT: architect] Specification creation failed: {result.message}")
        
        return {
            "success": result.success,
            "phase": "create-spec", 
            "message": result.message,
            "data": result.data,
            "next_command": "create-tasks" if result.success else None
        }
    
    async def create_tasks(self) -> Dict[str, Any]:
        """
        Break specification into actionable development tasks.
        
        Equivalent to: @.agent-os/instructions/core/create-tasks.md
        """
        logger.info(f"📋 [PROJECT: {self.project_id}] [AGENT: product] Creating tasks from specification")
        
        # Ensure we have specification first
        if 'specification' not in self.workflow_state:
            return {
                "success": False,
                "phase": "create-tasks",
                "message": "No specification found. Run create-spec first.",
                "data": {},
                "next_command": "create-spec"
            }
        
        deps = SpecDrivenDependencies(
            project_id=self.project_id,
            project_path=self.project_path,
            workflow_phase=WorkflowPhase.CREATE_TASKS
        )
        
        prompt = "Break specification into actionable tasks"
        result = await self.workflow_agent.run(prompt, deps)
        
        if result.success:
            self.workflow_state['tasks'] = result.data
            logger.info(f"✅ [PROJECT: {self.project_id}] [AGENT: product] Tasks created successfully")
        else:
            logger.error(f"❌ [PROJECT: {self.project_id}] [AGENT: product] Task creation failed: {result.message}")
        
        return {
            "success": result.success,
            "phase": "create-tasks",
            "message": result.message, 
            "data": result.data,
            "next_command": "execute-tasks" if result.success else None
        }
    
    async def execute_tasks(self) -> Dict[str, Any]:
        """
        Execute tasks with specialized agents in parallel.
        
        Equivalent to: @.agent-os/instructions/core/execute-tasks.md
        """
        logger.info(f"🔧 [PROJECT: {self.project_id}] [AGENT: orchestrator] Executing tasks with specialized agents")
        
        # Ensure we have tasks first
        if 'tasks' not in self.workflow_state:
            return {
                "success": False,
                "phase": "execute-tasks",
                "message": "No tasks found. Run create-tasks first.",
                "data": {},
                "next_command": "create-tasks"
            }
        
        deps = SpecDrivenDependencies(
            project_id=self.project_id,
            project_path=self.project_path,
            workflow_phase=WorkflowPhase.EXECUTE_TASKS
        )
        
        prompt = "Execute all tasks with parallel agent coordination"
        result = await self.workflow_agent.run(prompt, deps)
        
        if result.success:
            self.workflow_state['execution'] = result.data
            logger.info(f"✅ [PROJECT: {self.project_id}] [AGENT: orchestrator] Task execution completed")
        else:
            logger.error(f"❌ [PROJECT: {self.project_id}] [AGENT: orchestrator] Task execution failed: {result.message}")
        
        return {
            "success": result.success,
            "phase": "execute-tasks",
            "message": result.message,
            "data": result.data,
            "next_command": "complete-tasks" if result.success else None
        }
    
    async def complete_tasks(self) -> Dict[str, Any]:
        """
        Validate completion with quality gates and finalization.
        
        Equivalent to: @.agent-os/instructions/core/complete-tasks.md
        """
        logger.info(f"🏁 [PROJECT: {self.project_id}] [AGENT: testing] Completing tasks with quality validation")
        
        # Ensure we have execution results first
        if 'execution' not in self.workflow_state:
            return {
                "success": False,
                "phase": "complete-tasks",
                "message": "No execution results found. Run execute-tasks first.",
                "data": {},
                "next_command": "execute-tasks"
            }
        
        deps = SpecDrivenDependencies(
            project_id=self.project_id,
            project_path=self.project_path,
            workflow_phase=WorkflowPhase.COMPLETE_TASKS
        )
        
        prompt = "Validate completion and run quality gates"
        result = await self.workflow_agent.run(prompt, deps)
        
        if result.success:
            self.workflow_state['completion'] = result.data
            logger.info(f"✅ [PROJECT: {self.project_id}] [AGENT: testing] All tasks completed with quality validation")
        else:
            logger.error(f"❌ [PROJECT: {self.project_id}] [AGENT: testing] Task completion failed: {result.message}")
        
        return {
            "success": result.success,
            "phase": "complete-tasks",
            "message": result.message,
            "data": result.data,
            "next_command": None  # Workflow complete
        }
    
    async def run_full_workflow(self, feature_description: str, 
                               user_requirements: str = "") -> Dict[str, Any]:
        """
        Run complete spec-driven development workflow.
        
        Executes all phases:
        1. analyze-product
        2. create-spec  
        3. create-tasks
        4. execute-tasks
        5. complete-tasks
        """
        logger.info(f"🚀 [PROJECT: {self.project_id}] [AGENT: spec_workflow] Starting full spec-driven workflow for: {feature_description}")
        
        workflow_results = {
            "workflow_id": f"{self.project_id}_{hash(feature_description)}",
            "feature": feature_description,
            "phases": {},
            "overall_success": True,
            "completion_time": None
        }
        
        # Phase 1: Analyze Product
        result1 = await self.analyze_product(user_requirements)
        workflow_results["phases"]["analyze_product"] = result1
        if not result1["success"]:
            workflow_results["overall_success"] = False
            return workflow_results
        
        # Phase 2: Create Specification
        result2 = await self.create_spec(feature_description)
        workflow_results["phases"]["create_spec"] = result2
        if not result2["success"]:
            workflow_results["overall_success"] = False
            return workflow_results
        
        # Phase 3: Create Tasks
        result3 = await self.create_tasks()
        workflow_results["phases"]["create_tasks"] = result3
        if not result3["success"]:
            workflow_results["overall_success"] = False
            return workflow_results
        
        # Phase 4: Execute Tasks
        result4 = await self.execute_tasks()
        workflow_results["phases"]["execute_tasks"] = result4
        if not result4["success"]:
            workflow_results["overall_success"] = False
            return workflow_results
        
        # Phase 5: Complete Tasks
        result5 = await self.complete_tasks()
        workflow_results["phases"]["complete_tasks"] = result5
        if not result5["success"]:
            workflow_results["overall_success"] = False
            return workflow_results
        
        logger.info(f"🎉 [PROJECT: {self.project_id}] [AGENT: spec_workflow] Full spec-driven workflow completed successfully")
        return workflow_results
    
    def get_workflow_status(self) -> Dict[str, Any]:
        """Get current workflow state and progress."""
        return {
            "project_id": self.project_id,
            "project_path": self.project_path,
            "workflow_state": self.workflow_state,
            "available_commands": [
                "analyze_product",
                "create_spec", 
                "create_tasks",
                "execute_tasks", 
                "complete_tasks",
                "run_full_workflow"
            ],
            "current_phase": self._get_current_phase()
        }
    
    def _get_current_phase(self) -> str:
        """Determine current workflow phase based on state."""
        if 'completion' in self.workflow_state:
            return "completed"
        elif 'execution' in self.workflow_state:
            return "executing"
        elif 'tasks' in self.workflow_state:
            return "tasks_created"
        elif 'specification' in self.workflow_state:
            return "spec_created"
        elif 'analysis' in self.workflow_state:
            return "analyzed"
        else:
            return "not_started"