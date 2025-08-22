"""
Base Agent class for all PydanticAI agents in the Archon system.

This provides common functionality and dependency injection for all agents.
"""

import asyncio
import logging
import os
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Generic, TypeVar, Optional, Dict, List

from pydantic import BaseModel
from pydantic_ai import Agent

# Import Supabase for direct database access
try:
    from supabase import create_client, Client
except ImportError:
    create_client = None
    Client = None

logger = logging.getLogger(__name__)


@dataclass
class ArchonDependencies:
    """Base dependencies for all Archon agents."""

    request_id: str | None = None
    user_id: str | None = None
    trace_id: str | None = None
    # Supabase client for agent memory operations
    supabase_client: Optional[Client] = None


# Type variables for generic agent typing
DepsT = TypeVar("DepsT", bound=ArchonDependencies)
OutputT = TypeVar("OutputT")


class BaseAgentOutput(BaseModel):
    """Base output model for all agent responses."""

    success: bool
    message: str
    data: dict[str, Any] | None = None
    errors: list[str] | None = None


class AgentMemory(BaseModel):
    """Model for agent memory entries."""
    
    id: str = None
    agent_name: str
    memory_type: str  # 'conversation', 'learning', 'context', 'preference'
    content: str
    metadata: Dict[str, Any] = {}
    user_id: Optional[str] = None
    project_id: Optional[str] = None
    tags: List[str] = []
    importance: int = 5  # 1-10 scale
    created_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None


class AgentFinding(BaseModel):
    """Model for agent discoveries and insights."""
    
    id: str = None
    agent_name: str
    finding_type: str  # 'insight', 'pattern', 'recommendation', 'warning'
    title: str
    description: str
    confidence: float  # 0.0-1.0
    evidence: Dict[str, Any] = {}
    project_id: Optional[str] = None
    user_id: Optional[str] = None
    created_at: Optional[datetime] = None


class RateLimitHandler:
    """Handles OpenAI rate limiting with exponential backoff."""

    def __init__(self, max_retries: int = 5, base_delay: float = 1.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.last_request_time = 0
        self.min_request_interval = 0.1  # Minimum 100ms between requests

    async def execute_with_rate_limit(self, func, *args, progress_callback=None, **kwargs):
        """Execute a function with rate limiting protection."""
        retries = 0

        while retries <= self.max_retries:
            try:
                # Ensure minimum interval between requests
                current_time = time.time()
                time_since_last = current_time - self.last_request_time
                if time_since_last < self.min_request_interval:
                    await asyncio.sleep(self.min_request_interval - time_since_last)

                self.last_request_time = time.time()
                return await func(*args, **kwargs)

            except Exception as e:
                error_str = str(e).lower()
                full_error = str(e)

                logger.debug(f"Agent error caught: {full_error}")
                logger.debug(f"Error type: {type(e).__name__}")
                logger.debug(f"Error class: {e.__class__.__module__}.{e.__class__.__name__}")

                # Check for different types of rate limits
                is_rate_limit = (
                    "rate limit" in error_str
                    or "429" in error_str
                    or "request_limit" in error_str  # New: catch PydanticAI limits
                    or "exceed" in error_str
                )

                if is_rate_limit:
                    retries += 1
                    if retries > self.max_retries:
                        logger.debug(f"Max retries exceeded for rate limit: {full_error}")
                        if progress_callback:
                            await progress_callback({
                                "step": "ai_generation",
                                "log": f"❌ Rate limit exceeded after {self.max_retries} retries",
                            })
                        raise Exception(
                            f"Rate limit exceeded after {self.max_retries} retries: {full_error}"
                        )

                    # Extract wait time from error message if available
                    wait_time = self._extract_wait_time(full_error)
                    if wait_time is None:
                        # Use exponential backoff
                        wait_time = self.base_delay * (2 ** (retries - 1))

                    logger.info(
                        f"Rate limit hit. Type: {type(e).__name__}, Waiting {wait_time:.2f}s before retry {retries}/{self.max_retries}"
                    )

                    # Send progress update if callback provided
                    if progress_callback:
                        await progress_callback({
                            "step": "ai_generation",
                            "log": f"⏱️ Rate limit hit. Waiting {wait_time:.0f}s before retry {retries}/{self.max_retries}",
                        })

                    await asyncio.sleep(wait_time)
                    continue
                else:
                    # Non-rate-limit error, re-raise immediately
                    logger.debug(f"Non-rate-limit error, re-raising: {full_error}")
                    if progress_callback:
                        await progress_callback({
                            "step": "ai_generation",
                            "log": f"❌ Error: {str(e)}",
                        })
                    raise

        raise Exception(f"Failed after {self.max_retries} retries")

    def _extract_wait_time(self, error_message: str) -> float | None:
        """Extract wait time from OpenAI error message."""
        try:
            # Look for patterns like "Please try again in 1.242s"
            import re

            match = re.search(r"try again in (\d+(?:\.\d+)?)s", error_message)
            if match:
                return float(match.group(1))
        except:
            pass
        return None


class BaseAgent(ABC, Generic[DepsT, OutputT]):
    """
    Base class for all PydanticAI agents in the Archon system.

    Provides common functionality like:
    - Error handling and retries
    - Rate limiting protection
    - Logging and monitoring
    - Standard dependency injection
    - Common tools and utilities
    """

    def __init__(
        self,
        model: str = "openai:gpt-4o",
        name: str = None,
        retries: int = 3,
        enable_rate_limiting: bool = True,
        **agent_kwargs,
    ):
        self.model = model
        self.name = name or self.__class__.__name__
        self.retries = retries
        self.enable_rate_limiting = enable_rate_limiting

        # Initialize rate limiting
        if self.enable_rate_limiting:
            self.rate_limiter = RateLimitHandler(max_retries=retries)
        else:
            self.rate_limiter = None

        # Initialize the PydanticAI agent
        self._agent = self._create_agent(**agent_kwargs)

        # Setup logging
        self.logger = logging.getLogger(f"agents.{self.name}")

    @abstractmethod
    def _create_agent(self, **kwargs) -> Agent:
        """Create and configure the PydanticAI agent. Must be implemented by subclasses."""
        pass

    @abstractmethod
    def get_system_prompt(self) -> str:
        """Get the system prompt for this agent. Must be implemented by subclasses."""
        pass

    async def run(self, user_prompt: str, deps: DepsT) -> OutputT:
        """
        Run the agent with rate limiting protection.

        Args:
            user_prompt: The user's input prompt
            deps: Dependencies for the agent

        Returns:
            The agent's structured output
        """
        if self.rate_limiter:
            # Extract progress callback from deps if available
            progress_callback = getattr(deps, "progress_callback", None)
            return await self.rate_limiter.execute_with_rate_limit(
                self._run_agent, user_prompt, deps, progress_callback=progress_callback
            )
        else:
            return await self._run_agent(user_prompt, deps)

    async def _run_agent(self, user_prompt: str, deps: DepsT) -> OutputT:
        """Internal method to run the agent."""
        try:
            # Add timeout to prevent hanging
            result = await asyncio.wait_for(
                self._agent.run(user_prompt, deps=deps),
                timeout=120.0,  # 2 minute timeout for agent operations
            )
            self.logger.info(f"Agent {self.name} completed successfully")
            # PydanticAI returns a RunResult with data attribute
            return result.data
        except TimeoutError:
            self.logger.error(f"Agent {self.name} timed out after 120 seconds")
            raise Exception(f"Agent {self.name} operation timed out - taking too long to respond")
        except Exception as e:
            self.logger.error(f"Agent {self.name} failed: {str(e)}")
            raise

    def run_stream(self, user_prompt: str, deps: DepsT):
        """
        Run the agent with streaming output.

        Args:
            user_prompt: The user's input prompt
            deps: Dependencies for the agent

        Returns:
            Async context manager for streaming results
        """
        # Note: Rate limiting not supported for streaming to avoid complexity
        # The async context manager pattern doesn't work well with rate limiting
        self.logger.info(f"Starting streaming for agent {self.name}")
        # run_stream returns an async context manager directly, not a coroutine
        return self._agent.run_stream(user_prompt, deps=deps)

    def add_tool(self, func, **tool_kwargs):
        """
        Add a tool function to the agent.

        Args:
            func: The function to register as a tool
            **tool_kwargs: Additional arguments for the tool decorator
        """
        return self._agent.tool(**tool_kwargs)(func)

    def add_system_prompt_function(self, func):
        """
        Add a dynamic system prompt function to the agent.

        Args:
            func: The function to register as a system prompt
        """
        return self._agent.system_prompt(func)

    @property
    def agent(self) -> Agent:
        """Get the underlying PydanticAI agent instance."""
        return self._agent
    
    # ================================
    # MEMORY SYSTEM METHODS
    # ================================
    
    def _get_supabase_client(self, deps: DepsT) -> Client:
        """Get Supabase client from dependencies or create one."""
        if deps.supabase_client:
            return deps.supabase_client
        
        # Fallback: create client from environment variables
        supabase_url = os.getenv("SUPABASE_URL")
        supabase_key = os.getenv("SUPABASE_SERVICE_KEY")
        
        if not supabase_url or not supabase_key:
            raise ValueError("Supabase credentials not available in dependencies or environment")
        
        if create_client is None:
            raise ImportError("Supabase client not available - install 'supabase' package")
        
        return create_client(supabase_url, supabase_key)
    
    async def save_memory(
        self, 
        deps: DepsT,
        memory_type: str,
        content: str,
        metadata: Dict[str, Any] = None,
        tags: List[str] = None,
        importance: int = 5,
        expires_at: datetime = None
    ) -> str:
        """
        Save a memory entry for this agent.
        
        Args:
            deps: Agent dependencies with Supabase client
            memory_type: Type of memory ('conversation', 'learning', 'context', 'preference')
            content: The memory content to save
            metadata: Additional metadata
            tags: Tags for categorizing the memory
            importance: Importance score 1-10
            expires_at: When the memory should expire (optional)
            
        Returns:
            Memory ID
        """
        try:
            supabase = self._get_supabase_client(deps)
            memory_id = str(uuid.uuid4())
            
            memory_data = {
                "id": memory_id,
                "agent_name": self.name,
                "memory_type": memory_type,
                "content": content,
                "metadata": metadata or {},
                "user_id": deps.user_id,
                "project_id": getattr(deps, 'project_id', None),
                "tags": tags or [],
                "importance": importance,
                "created_at": datetime.utcnow().isoformat(),
                "expires_at": expires_at.isoformat() if expires_at else None
            }
            
            result = supabase.table("agent_memories").insert(memory_data).execute()
            
            self.logger.info(f"Saved {memory_type} memory: {memory_id}")
            return memory_id
            
        except Exception as e:
            self.logger.error(f"Failed to save memory: {e}")
            raise
    
    async def recall_memories(
        self,
        deps: DepsT,
        memory_type: str = None,
        tags: List[str] = None,
        min_importance: int = 1,
        limit: int = 10
    ) -> List[AgentMemory]:
        """
        Recall memories for this agent.
        
        Args:
            deps: Agent dependencies with Supabase client
            memory_type: Filter by memory type (optional)
            tags: Filter by tags (optional)
            min_importance: Minimum importance score
            limit: Maximum number of memories to return
            
        Returns:
            List of AgentMemory objects
        """
        try:
            supabase = self._get_supabase_client(deps)
            
            query = supabase.table("agent_memories").select("*")
            query = query.eq("agent_name", self.name)
            query = query.gte("importance", min_importance)
            query = query.order("importance", desc=True)
            query = query.order("created_at", desc=True)
            query = query.limit(limit)
            
            # Add filters
            if memory_type:
                query = query.eq("memory_type", memory_type)
            
            if deps.user_id:
                query = query.eq("user_id", deps.user_id)
                
            if hasattr(deps, 'project_id') and deps.project_id:
                query = query.eq("project_id", deps.project_id)
            
            # Filter out expired memories
            current_time = datetime.utcnow().isoformat()
            query = query.or_("expires_at.is.null,expires_at.gt." + current_time)
            
            result = query.execute()
            
            memories = []
            for row in result.data:
                # Filter by tags if specified
                if tags and not any(tag in row.get('tags', []) for tag in tags):
                    continue
                
                memories.append(AgentMemory(**row))
            
            self.logger.info(f"Recalled {len(memories)} memories")
            return memories
            
        except Exception as e:
            self.logger.error(f"Failed to recall memories: {e}")
            return []
    
    async def save_finding(
        self,
        deps: DepsT,
        finding_type: str,
        title: str,
        description: str,
        confidence: float,
        evidence: Dict[str, Any] = None
    ) -> str:
        """
        Save a finding or insight discovered by this agent.
        
        Args:
            deps: Agent dependencies with Supabase client
            finding_type: Type of finding ('insight', 'pattern', 'recommendation', 'warning')
            title: Brief title of the finding
            description: Detailed description
            confidence: Confidence score 0.0-1.0
            evidence: Supporting evidence
            
        Returns:
            Finding ID
        """
        try:
            supabase = self._get_supabase_client(deps)
            finding_id = str(uuid.uuid4())
            
            finding_data = {
                "id": finding_id,
                "agent_name": self.name,
                "finding_type": finding_type,
                "title": title,
                "description": description,
                "confidence": confidence,
                "evidence": evidence or {},
                "project_id": getattr(deps, 'project_id', None),
                "user_id": deps.user_id,
                "created_at": datetime.utcnow().isoformat()
            }
            
            result = supabase.table("agent_findings").insert(finding_data).execute()
            
            self.logger.info(f"Saved {finding_type} finding: {title}")
            return finding_id
            
        except Exception as e:
            self.logger.error(f"Failed to save finding: {e}")
            raise
    
    async def get_findings(
        self,
        deps: DepsT,
        finding_type: str = None,
        min_confidence: float = 0.0,
        limit: int = 20
    ) -> List[AgentFinding]:
        """
        Get findings and insights from this agent.
        
        Args:
            deps: Agent dependencies with Supabase client
            finding_type: Filter by finding type (optional)
            min_confidence: Minimum confidence score
            limit: Maximum number of findings to return
            
        Returns:
            List of AgentFinding objects
        """
        try:
            supabase = self._get_supabase_client(deps)
            
            query = supabase.table("agent_findings").select("*")
            query = query.eq("agent_name", self.name)
            query = query.gte("confidence", min_confidence)
            query = query.order("confidence", desc=True)
            query = query.order("created_at", desc=True)
            query = query.limit(limit)
            
            if finding_type:
                query = query.eq("finding_type", finding_type)
                
            if deps.user_id:
                query = query.eq("user_id", deps.user_id)
                
            if hasattr(deps, 'project_id') and deps.project_id:
                query = query.eq("project_id", deps.project_id)
            
            result = query.execute()
            
            findings = [AgentFinding(**row) for row in result.data]
            
            self.logger.info(f"Retrieved {len(findings)} findings")
            return findings
            
        except Exception as e:
            self.logger.error(f"Failed to get findings: {e}")
            return []
    
    async def update_memory_importance(
        self,
        deps: DepsT,
        memory_id: str,
        new_importance: int
    ) -> bool:
        """
        Update the importance score of a memory.
        
        Args:
            deps: Agent dependencies with Supabase client
            memory_id: ID of the memory to update
            new_importance: New importance score 1-10
            
        Returns:
            Success status
        """
        try:
            supabase = self._get_supabase_client(deps)
            
            result = supabase.table("agent_memories")\
                .update({"importance": new_importance})\
                .eq("id", memory_id)\
                .eq("agent_name", self.name)\
                .execute()
            
            self.logger.info(f"Updated memory importance: {memory_id} -> {new_importance}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update memory importance: {e}")
            return False
