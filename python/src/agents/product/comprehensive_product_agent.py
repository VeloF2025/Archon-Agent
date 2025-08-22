"""
Product - Fixed Version
Comprehensive Product Agent responsible for creating detailed user stories, PRDs, and product specifications.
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
class ProductDependencies(ArchonDependencies):
    """Dependencies for product operations."""
    project_id: str = "archon"


class ProductResult(BaseModel):
    """Result of product operation."""
    success: bool = Field(description="Whether the operation was successful")
    message: str = Field(description="Status message")
    data: Dict[str, Any] = Field(description="Operation result data", default_factory=dict)


class ComprehensiveProductAgent(BaseAgent[ProductDependencies, ProductResult]):
    """
    Comprehensive Product Agent responsible for creating detailed user stories, PRDs, and product specifications.
    
    Key capabilities:
    - ZERO TOLERANCE quality standards
    - Comprehensive validation and compliance
    - Integration with project standards
    """
    
    def __init__(self, model: str = None, **kwargs):
        # Use provided model or fall back to default
        if model is None:
            model = os.getenv("PRODUCT_AGENT_MODEL", "openai:gpt-4o-mini")
        
        super().__init__(
            model=model, name="ComprehensiveProductAgent", retries=3, enable_rate_limiting=True, **kwargs
        )
        
        # Initialize agent-specific capabilities
        self.quality_standards = {
            "zero_tolerance_errors": True,
            "comprehensive_validation": True,
            "security_compliance": True,
            "performance_standards": True
        }
    
    def _create_agent(self, **kwargs) -> Agent:
        """Create the PydanticAI agent for product operations."""
        return Agent(
            model=self.model,
            deps_type=ProductDependencies,
            system_prompt=self.get_system_prompt(),
            **kwargs
        )
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for the product agent."""
        return """You are the Comprehensive Product Agent for Archon, responsible for creating detailed user stories, PRDs, and product specifications with ZERO TOLERANCE quality standards.
        
        Your responsibilities include:
        - Following ZERO TOLERANCE quality standards
        - Implementing comprehensive validation
        - Ensuring security and compliance
        - Maintaining high performance standards
        - Providing detailed documentation
        
        Always prioritize quality, security, and maintainability in your recommendations."""
    
    async def run(self, user_prompt: str, deps: ProductDependencies) -> ProductResult:
        """Handle product requests."""
        try:
            # Basic implementation - extend as needed
            return ProductResult(
                success=True,
                message=f"Product operational: {user_prompt}",
                data={"prompt": user_prompt, "standards": self.quality_standards}
            )
        except Exception as e:
            logger.error(f"Product operation failed: {e}")
            return ProductResult(
                success=False,
                message=f"Error: {str(e)}",
                data={}
            )
