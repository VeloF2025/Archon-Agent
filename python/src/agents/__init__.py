"""
Agents module for PydanticAI-powered agents in the Archon system.

This module contains various specialized agents for different tasks:
- DocumentAgent: Processes and validates project documentation
- Context Management: Deduplication and selective extraction (Agent-OS inspired)
- Comprehensive Agents: Product, Builder, Security, Testing, UX
- Workflow System: Structured workflows with pre/post-flight checks
- Orchestration: LangGraph-based parallel execution
- Auto-Accept Learning: Approval pattern recognition

All agents are built using PydanticAI for type safety and structured outputs.
"""

from .base_agent import BaseAgent
from .document_agent import DocumentAgent

# Enhanced agents
from .common.enhanced_base import EnhancedBaseAgent
from .common.rag_router import RAGRouter
from .common.hallucination_checker import HallucinationChecker

# Context management (Agent-OS inspired)
from .context.context_manager_agent import ContextManagerAgent

# Comprehensive specialized agents
from .product.comprehensive_product_agent import ComprehensiveProductAgent
from .builder.comprehensive_builder_agent import ComprehensiveBuilderAgent
from .security.comprehensive_security_agent import ComprehensiveSecurityAgent
from .testing.comprehensive_testing_agent import ComprehensiveTestingAgent
from .ux.comprehensive_ux_agent import ComprehensiveUXAgent

# Workflow and orchestration
from .workflows.structured_workflow_system import StructuredWorkflowSystem
from .orchestrator.langgraph_orchestrator import LangGraphOrchestrator

# Automation
from .automation.auto_accept_learning_agent import AutoAcceptLearningAgent

# Architecture
from .architect.enhanced_architect import EnhancedArchitectAgent

__all__ = [
    "BaseAgent",
    "DocumentAgent",
    "EnhancedBaseAgent",
    "RAGRouter",
    "HallucinationChecker",
    "ContextManagerAgent",
    "ComprehensiveProductAgent",
    "ComprehensiveBuilderAgent",
    "ComprehensiveSecurityAgent",
    "ComprehensiveTestingAgent",
    "ComprehensiveUXAgent",
    "StructuredWorkflowSystem",
    "LangGraphOrchestrator",
    "AutoAcceptLearningAgent",
    "EnhancedArchitectAgent"
]
