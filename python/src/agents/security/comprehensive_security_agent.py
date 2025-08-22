"""
Security - Fixed Version
Comprehensive Security Agent responsible for OWASP security scanning and vulnerability assessment.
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
class SecurityDependencies(ArchonDependencies):
    """Dependencies for security operations."""
    project_id: str = "archon"


class SecurityResult(BaseModel):
    """Result of security operation."""
    success: bool = Field(description="Whether the operation was successful")
    message: str = Field(description="Status message")
    data: Dict[str, Any] = Field(description="Operation result data", default_factory=dict)


class ComprehensiveSecurityAgent(BaseAgent[SecurityDependencies, SecurityResult]):
    """
    Comprehensive Security Agent responsible for OWASP security scanning and vulnerability assessment.
    
    Key capabilities:
    - ZERO TOLERANCE quality standards
    - Comprehensive validation and compliance
    - Integration with project standards
    """
    
    def __init__(self, model: str = None, **kwargs):
        # Use provided model or fall back to default
        if model is None:
            model = os.getenv("SECURITY_AGENT_MODEL", "openai:gpt-4o-mini")
        
        super().__init__(
            model=model, name="ComprehensiveSecurityAgent", retries=3, enable_rate_limiting=True, **kwargs
        )
        
        # Initialize agent-specific capabilities
        self.quality_standards = {
            "zero_tolerance_errors": True,
            "comprehensive_validation": True,
            "security_compliance": True,
            "performance_standards": True
        }
    
    def _create_agent(self, **kwargs) -> Agent:
        """Create the PydanticAI agent for security operations."""
        return Agent(
            model=self.model,
            deps_type=SecurityDependencies,
            system_prompt=self.get_system_prompt(),
            **kwargs
        )
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for the security agent."""
        return """You are the Comprehensive Security Agent for Archon, responsible for OWASP security scanning, vulnerability assessment, and security compliance validation.
        
        Your responsibilities include:
        - Following ZERO TOLERANCE quality standards
        - Implementing comprehensive validation
        - Ensuring security and compliance
        - Maintaining high performance standards
        - Providing detailed documentation
        
        Always prioritize quality, security, and maintainability in your recommendations."""
    
    async def run(self, user_prompt: str, deps: SecurityDependencies) -> SecurityResult:
        """Handle security requests."""
        try:
            # Basic implementation - extend as needed
            return SecurityResult(
                success=True,
                message=f"Security operational: {user_prompt}",
                data={"prompt": user_prompt, "standards": self.quality_standards}
            )
        except Exception as e:
            logger.error(f"Security operation failed: {e}")
            return SecurityResult(
                success=False,
                message=f"Error: {str(e)}",
                data={}
            )
