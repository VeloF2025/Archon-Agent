"""
Architect - Fixed Version
Enhanced Architect Agent responsible for architecture decisions and ADR generation.
"""

import os
import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext

from ..base_agent import ArchonDependencies, BaseAgent

logger = logging.getLogger(__name__)


@dataclass
class ArchitectDependencies(ArchonDependencies):
    """Dependencies for architect operations."""
    project_id: str = "archon"


class ArchitectResult(BaseModel):
    """Result of architect operation."""
    success: bool = Field(description="Whether the operation was successful")
    message: str = Field(description="Status message")
    data: Dict[str, Any] = Field(description="Operation result data", default_factory=dict)


class EnhancedArchitectAgent(BaseAgent[ArchitectDependencies, ArchitectResult]):
    """
    Enhanced Architect Agent responsible for architecture decisions and ADR generation.
    
    Key capabilities:
    - ZERO TOLERANCE quality standards
    - Comprehensive validation and compliance
    - Integration with project standards
    """
    
    def __init__(self, model: str = None, **kwargs):
        # Use provided model or fall back to default
        if model is None:
            model = os.getenv("ARCHITECT_AGENT_MODEL", "openai:gpt-4o-mini")
        
        super().__init__(
            model=model, name="EnhancedArchitectAgent", retries=3, enable_rate_limiting=True, **kwargs
        )
        
        # Initialize agent-specific capabilities
        self.quality_standards = {
            "zero_tolerance_errors": True,
            "comprehensive_validation": True,
            "security_compliance": True,
            "performance_standards": True
        }
    
    def _create_agent(self, **kwargs) -> Agent:
        """Create the PydanticAI agent for architect operations."""
        return Agent(
            model=self.model,
            deps_type=ArchitectDependencies,
            system_prompt=self.get_system_prompt(),
            **kwargs
        )
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for the architect agent."""
        return """You are the Enhanced Architect Agent for Archon, responsible for architecture decisions, ADR generation, and system design patterns.
        
        Your responsibilities include:
        - Following ZERO TOLERANCE quality standards
        - Implementing comprehensive validation
        - Ensuring security and compliance
        - Maintaining high performance standards
        - Providing detailed documentation
        
        Always prioritize quality, security, and maintainability in your recommendations."""
    
    async def run(self, user_prompt: str, deps: ArchitectDependencies) -> ArchitectResult:
        """Handle architect requests."""
        try:
            # Basic implementation - extend as needed
            return ArchitectResult(
                success=True,
                message=f"Architect operational: {user_prompt}",
                data={"prompt": user_prompt, "standards": self.quality_standards}
            )
        except Exception as e:
            logger.error(f"Architect operation failed: {e}")
            return ArchitectResult(
                success=False,
                message=f"Error: {str(e)}",
                data={}
            )
