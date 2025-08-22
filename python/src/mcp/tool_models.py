"""
MCP Tool Models - Simple definitions for Tool and ToolResult
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class Tool:
    """MCP Tool definition"""
    name: str
    description: str
    parameters: Dict[str, Any]


@dataclass 
class ToolResult:
    """MCP Tool execution result"""
    success: bool
    content: Optional[str] = None
    error: Optional[str] = None
    data: Optional[Dict[str, Any]] = None