"""
Context Manager Agent - Inspired by Agent-OS Context-Fetcher

This agent manages context efficiently by:
- Checking if information already exists in context before fetching
- Performing selective content extraction
- Deduplicating information across agents
- Reducing token usage and redundant queries
- Managing context windows intelligently
"""

import asyncio
import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Tuple, Set
from collections import deque
import json

from pydantic import Field
from pydantic_ai import Agent
from pydantic_ai.messages import ModelMessage

from ..common.enhanced_base import EnhancedBaseAgent
from ..common.rag_router import RAGRouter, QueryType
from ..knowledge_graph.neo4j_integration import Neo4jKnowledgeGraph, NodeType, KnowledgeNode


class ContentType(Enum):
    """Types of content that can be managed."""
    SPECIFICATION = "specification"
    DOCUMENTATION = "documentation"
    CODE = "code"
    TEST = "test"
    STANDARD = "standard"
    TASK = "task"
    DECISION = "decision"
    CONTEXT = "context"


class ExtractionStrategy(Enum):
    """Strategies for extracting content."""
    FULL = "full"  # Get entire content
    SELECTIVE = "selective"  # Extract specific sections
    GREP = "grep"  # Use pattern matching
    SUMMARY = "summary"  # Get summarized version
    DIFF = "diff"  # Get only changes


@dataclass
class ContextEntry:
    """Represents a piece of content in context."""
    id: str
    content_type: ContentType
    source: str  # File path or source identifier
    content: str
    hash: str  # Content hash for deduplication
    timestamp: datetime
    access_count: int = 0
    last_accessed: Optional[datetime] = None
    extracted_sections: List[str] = field(default_factory=list)  # Track what was extracted
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ContextQuery:
    """Query for context retrieval."""
    query: str
    content_type: Optional[ContentType] = None
    source_pattern: Optional[str] = None
    extraction_strategy: ExtractionStrategy = ExtractionStrategy.SELECTIVE
    include_metadata: bool = False
    max_age_hours: Optional[int] = None


@dataclass
class ContextStats:
    """Statistics about context usage."""
    total_entries: int
    unique_sources: int
    total_tokens: int
    cache_hits: int
    cache_misses: int
    dedup_saves: int
    avg_access_count: float
    most_accessed: List[Tuple[str, int]]


class ContextManagerAgent(EnhancedBaseAgent):
    """
    Context Manager Agent inspired by Agent-OS context-fetcher.
    
    Efficiently manages context to avoid redundancy and reduce token usage:
    - Checks existing context before fetching new information
    - Performs selective extraction of relevant sections
    - Deduplicates content across queries
    - Manages context window intelligently
    - Provides context analytics
    """
    
    def __init__(self, model: str = "openai:gpt-4o-mini", project_id: str = "archon", max_context_size: int = 100000):
        # Initialize BaseAgent with model
        super(BaseAgent, self).__init__()
        self.model = model
        self.project_id = project_id
        
        # Context storage
        self.context_cache: Dict[str, ContextEntry] = {}
        self.content_hashes: Set[str] = set()  # For deduplication
        self.access_history: deque = deque(maxlen=1000)  # Track access patterns
        
        # Configuration
        self.max_context_size = max_context_size
        self.max_entry_age_hours = 24
        self.selective_extraction_threshold = 5000  # Characters
        
        # Statistics
        self.stats = {
            "cache_hits": 0,
            "cache_misses": 0,
            "dedup_saves": 0,
            "tokens_saved": 0
        }
        
        # Knowledge graph for persistent storage
        self.knowledge_graph = Neo4jKnowledgeGraph()
        
    def _build_system_prompt(self) -> str:
        """Build system prompt for context management."""
        return """
        You are the Context Manager Agent, inspired by Agent-OS context-fetcher.
        
        CORE RESPONSIBILITIES:
        
        1. CONTEXT CHECK FIRST:
           - Always check if requested information already exists in context
           - Identify duplicate or similar content before fetching
           - Return cached content when available
        
        2. SELECTIVE EXTRACTION:
           - Extract only the specific sections needed
           - Use grep patterns for targeted searches
           - Avoid loading entire files when possible
        
        3. DEDUPLICATION:
           - Detect and prevent duplicate content
           - Merge similar information intelligently
           - Track content hashes for exact matching
        
        4. SMART RETRIEVAL:
           - Choose optimal extraction strategy
           - Summarize when full content isn't needed
           - Maintain metadata about sources
        
        5. CONTEXT WINDOW MANAGEMENT:
           - Monitor context size and age
           - Evict old or unused content
           - Prioritize frequently accessed information
        
        Your goal is to minimize token usage while ensuring all necessary information is available.
        """
    
    def _create_agent(self, **kwargs):
        """Create the PydanticAI agent for context management."""
        from pydantic_ai import Agent
        return Agent(
            model=self.model,
            system_prompt=self.get_system_prompt(),
            **kwargs
        )
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for the context manager agent."""
        return """You are the Context Manager Agent for Archon, responsible for intelligent context management and deduplication.
        
        Your role is to:
        1. Manage context efficiently to minimize token usage
        2. Detect and prevent duplicate content
        3. Extract only relevant information
        4. Maintain metadata about content sources
        5. Optimize context window utilization
        
        Always prioritize accuracy while minimizing redundancy."""
    
    async def fetch_with_dedup(
        self,
        query: ContextQuery,
        agent_name: Optional[str] = None
    ) -> Tuple[str, bool, Dict[str, Any]]:
        """
        Fetch content with deduplication check.
        
        Returns: (content, was_cached, metadata)
        """
        
        # Check if already in context
        existing_entry = await self._check_existing_context(query)
        if existing_entry:
            self.stats["cache_hits"] += 1
            self._update_access_stats(existing_entry)
            return (
                existing_entry.content,
                True,
                {
                    "source": existing_entry.source,
                    "cached": True,
                    "access_count": existing_entry.access_count,
                    "extracted_sections": existing_entry.extracted_sections
                }
            )
        
        # Not in context, need to fetch
        self.stats["cache_misses"] += 1
        
        # Fetch based on extraction strategy
        content = await self._fetch_content(query)
        
        if not content:
            return "", False, {"error": "Content not found"}
        
        # Check for duplicate content by hash
        content_hash = self._generate_content_hash(content)
        if content_hash in self.content_hashes:
            self.stats["dedup_saves"] += 1
            # Find the duplicate entry
            for entry_id, entry in self.context_cache.items():
                if entry.hash == content_hash:
                    self._update_access_stats(entry)
                    return (
                        entry.content,
                        True,
                        {
                            "source": entry.source,
                            "deduplicated": True,
                            "original_id": entry_id
                        }
                    )
        
        # Create new context entry
        entry = await self._create_context_entry(query, content, content_hash)
        
        # Manage context size
        await self._manage_context_window()
        
        return (
            entry.content,
            False,
            {
                "source": entry.source,
                "cached": False,
                "extraction_strategy": query.extraction_strategy.value
            }
        )
    
    async def check_in_context(self, content_query: str) -> bool:
        """Check if content matching the query exists in context."""
        
        # Simple string matching first
        for entry in self.context_cache.values():
            if content_query.lower() in entry.content.lower():
                return True
        
        # Check extracted sections
        for entry in self.context_cache.values():
            for section in entry.extracted_sections:
                if content_query.lower() in section.lower():
                    return True
        
        return False
    
    async def extract_selective(
        self,
        source: str,
        patterns: List[str],
        context_lines: int = 2
    ) -> str:
        """
        Extract only specific sections matching patterns.
        Inspired by Agent-OS selective reading.
        """
        
        try:
            # Read the source file
            source_path = Path(source)
            if not source_path.exists():
                return ""
            
            content = source_path.read_text(encoding='utf-8')
            lines = content.split('\n')
            
            extracted_sections = []
            extracted_line_numbers = set()
            
            for pattern in patterns:
                # Find matching lines
                for i, line in enumerate(lines):
                    if re.search(pattern, line, re.IGNORECASE):
                        # Extract with context
                        start = max(0, i - context_lines)
                        end = min(len(lines), i + context_lines + 1)
                        
                        for j in range(start, end):
                            extracted_line_numbers.add(j)
            
            # Build extracted content
            if extracted_line_numbers:
                sorted_lines = sorted(extracted_line_numbers)
                result_lines = []
                last_line = -1
                
                for line_num in sorted_lines:
                    if line_num > last_line + 1:
                        result_lines.append("...")
                    result_lines.append(f"{line_num + 1}: {lines[line_num]}")
                    last_line = line_num
                
                return "\n".join(result_lines)
            
            return ""
            
        except Exception as e:
            return f"Error extracting content: {str(e)}"
    
    async def grep_content(
        self,
        source_pattern: str,
        search_pattern: str,
        max_results: int = 10
    ) -> List[Dict[str, str]]:
        """
        Grep for specific patterns in files.
        Inspired by Agent-OS grep usage.
        """
        
        results = []
        source_path = Path(source_pattern)
        
        # Handle glob patterns
        if '*' in source_pattern:
            files = list(Path('.').glob(source_pattern))
        else:
            files = [source_path] if source_path.exists() else []
        
        for file_path in files[:max_results]:
            try:
                content = file_path.read_text(encoding='utf-8')
                lines = content.split('\n')
                
                for i, line in enumerate(lines):
                    if re.search(search_pattern, line, re.IGNORECASE):
                        results.append({
                            "file": str(file_path),
                            "line_number": i + 1,
                            "content": line.strip(),
                            "context": self._get_line_context(lines, i)
                        })
                        
                        if len(results) >= max_results:
                            break
                
            except Exception as e:
                continue
        
        return results
    
    async def get_context_stats(self) -> ContextStats:
        """Get statistics about context usage."""
        
        total_tokens = sum(len(entry.content.split()) for entry in self.context_cache.values())
        unique_sources = len(set(entry.source for entry in self.context_cache.values()))
        
        # Calculate most accessed
        access_counts = [(entry.id, entry.access_count) for entry in self.context_cache.values()]
        most_accessed = sorted(access_counts, key=lambda x: x[1], reverse=True)[:5]
        
        avg_access = (
            sum(entry.access_count for entry in self.context_cache.values()) / 
            len(self.context_cache) if self.context_cache else 0
        )
        
        return ContextStats(
            total_entries=len(self.context_cache),
            unique_sources=unique_sources,
            total_tokens=total_tokens,
            cache_hits=self.stats["cache_hits"],
            cache_misses=self.stats["cache_misses"],
            dedup_saves=self.stats["dedup_saves"],
            avg_access_count=avg_access,
            most_accessed=most_accessed
        )
    
    async def clear_old_context(self, max_age_hours: int = 24):
        """Clear context entries older than specified hours."""
        
        current_time = datetime.now()
        cutoff_time = current_time - timedelta(hours=max_age_hours)
        
        entries_to_remove = []
        for entry_id, entry in self.context_cache.items():
            if entry.timestamp < cutoff_time and entry.access_count < 3:
                entries_to_remove.append(entry_id)
        
        for entry_id in entries_to_remove:
            entry = self.context_cache.pop(entry_id)
            self.content_hashes.discard(entry.hash)
        
        return len(entries_to_remove)
    
    async def get_context_for_agent(
        self,
        agent_name: str,
        content_types: Optional[List[ContentType]] = None
    ) -> str:
        """Get all relevant context for a specific agent."""
        
        relevant_entries = []
        
        for entry in self.context_cache.values():
            # Filter by content type if specified
            if content_types and entry.content_type not in content_types:
                continue
            
            # Check if relevant to agent (could be enhanced with agent-specific logic)
            if self._is_relevant_to_agent(entry, agent_name):
                relevant_entries.append(entry)
        
        # Sort by access count and recency
        relevant_entries.sort(
            key=lambda e: (e.access_count, e.last_accessed or e.timestamp),
            reverse=True
        )
        
        # Build context string
        context_parts = []
        for entry in relevant_entries[:10]:  # Limit to top 10
            context_parts.append(f"📄 From {entry.source}:\n{entry.content}\n")
        
        return "\n".join(context_parts)
    
    async def _check_existing_context(
        self,
        query: ContextQuery
    ) -> Optional[ContextEntry]:
        """Check if query matches existing context."""
        
        for entry in self.context_cache.values():
            # Check content type match
            if query.content_type and entry.content_type != query.content_type:
                continue
            
            # Check source pattern match
            if query.source_pattern and not re.match(query.source_pattern, entry.source):
                continue
            
            # Check age
            if query.max_age_hours:
                age = (datetime.now() - entry.timestamp).total_seconds() / 3600
                if age > query.max_age_hours:
                    continue
            
            # Check content match
            if query.query.lower() in entry.content.lower():
                return entry
            
            # Check if query matches extracted sections
            for section in entry.extracted_sections:
                if query.query.lower() in section.lower():
                    return entry
        
        return None
    
    async def _fetch_content(self, query: ContextQuery) -> str:
        """Fetch content based on extraction strategy."""
        
        if query.extraction_strategy == ExtractionStrategy.FULL:
            # Fetch full content
            return await self._fetch_full_content(query)
        
        elif query.extraction_strategy == ExtractionStrategy.SELECTIVE:
            # Extract only relevant sections
            return await self._fetch_selective_content(query)
        
        elif query.extraction_strategy == ExtractionStrategy.GREP:
            # Use grep to find specific patterns
            results = await self.grep_content(
                query.source_pattern or "*",
                query.query
            )
            return self._format_grep_results(results)
        
        elif query.extraction_strategy == ExtractionStrategy.SUMMARY:
            # Get summarized version
            full_content = await self._fetch_full_content(query)
            return await self._summarize_content(full_content, query.query)
        
        elif query.extraction_strategy == ExtractionStrategy.DIFF:
            # Get only changes/differences
            return await self._fetch_diff_content(query)
        
        return ""
    
    async def _fetch_full_content(self, query: ContextQuery) -> str:
        """Fetch full content from source."""
        
        # Use RAG router for intelligent retrieval
        if query.content_type in [ContentType.DOCUMENTATION, ContentType.SPECIFICATION]:
            results = await self.intelligent_query(
                query.query,
                QueryType.VECTOR,
                5
            )
            return results
        
        # For code/test files, read directly if source is specified
        if query.source_pattern:
            try:
                source_path = Path(query.source_pattern)
                if source_path.exists():
                    return source_path.read_text(encoding='utf-8')
            except Exception:
                pass
        
        return ""
    
    async def _fetch_selective_content(self, query: ContextQuery) -> str:
        """Fetch only selective content."""
        
        # Determine patterns to search for
        patterns = self._generate_search_patterns(query.query)
        
        if query.source_pattern:
            return await self.extract_selective(
                query.source_pattern,
                patterns,
                context_lines=3
            )
        
        # Use RAG with selective extraction
        results = await self.intelligent_query(
            query.query,
            QueryType.HYBRID,
            3
        )
        
        # Extract only relevant parts
        if len(results) > self.selective_extraction_threshold:
            return await self._extract_relevant_sections(results, query.query)
        
        return results
    
    async def _summarize_content(self, content: str, focus: str) -> str:
        """Summarize content focusing on specific aspect."""
        
        if not content:
            return ""
        
        response = await self.agent.run(
            f"""
            Summarize the following content, focusing on: {focus}
            
            Content: {content[:10000]}  # Limit to prevent token overflow
            
            Provide a concise summary highlighting only the aspects related to: {focus}
            """,
            message_history=[]
        )
        
        return response.data
    
    async def _fetch_diff_content(self, query: ContextQuery) -> str:
        """Fetch only differences/changes."""
        
        # This would integrate with git or version control
        # For now, return a placeholder
        return f"Diff content for: {query.query}"
    
    def _generate_content_hash(self, content: str) -> str:
        """Generate hash for content deduplication."""
        return hashlib.sha256(content.encode()).hexdigest()
    
    async def _create_context_entry(
        self,
        query: ContextQuery,
        content: str,
        content_hash: str
    ) -> ContextEntry:
        """Create and store a new context entry."""
        
        entry_id = f"ctx_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{content_hash[:8]}"
        
        entry = ContextEntry(
            id=entry_id,
            content_type=query.content_type or ContentType.CONTEXT,
            source=query.source_pattern or "dynamic",
            content=content,
            hash=content_hash,
            timestamp=datetime.now(),
            extracted_sections=[query.query] if query.extraction_strategy == ExtractionStrategy.SELECTIVE else [],
            metadata={
                "extraction_strategy": query.extraction_strategy.value,
                "query": query.query
            }
        )
        
        # Store in cache
        self.context_cache[entry_id] = entry
        self.content_hashes.add(content_hash)
        
        # Store in knowledge graph for persistence
        await self._save_to_knowledge_graph(entry)
        
        return entry
    
    async def _manage_context_window(self):
        """Manage context window size by evicting old/unused entries."""
        
        current_size = sum(len(entry.content) for entry in self.context_cache.values())
        
        if current_size > self.max_context_size:
            # Sort by access count and age
            entries = list(self.context_cache.values())
            entries.sort(
                key=lambda e: (e.access_count, -(datetime.now() - e.timestamp).total_seconds())
            )
            
            # Remove least accessed/oldest entries
            while current_size > self.max_context_size * 0.8 and entries:
                entry = entries.pop(0)
                del self.context_cache[entry.id]
                self.content_hashes.discard(entry.hash)
                current_size -= len(entry.content)
    
    def _update_access_stats(self, entry: ContextEntry):
        """Update access statistics for an entry."""
        entry.access_count += 1
        entry.last_accessed = datetime.now()
        self.access_history.append({
            "entry_id": entry.id,
            "timestamp": datetime.now(),
            "source": entry.source
        })
    
    def _get_line_context(self, lines: List[str], line_index: int, context: int = 1) -> str:
        """Get context lines around a specific line."""
        start = max(0, line_index - context)
        end = min(len(lines), line_index + context + 1)
        return "\n".join(lines[start:end])
    
    def _format_grep_results(self, results: List[Dict[str, str]]) -> str:
        """Format grep results for display."""
        if not results:
            return "No matches found"
        
        formatted = []
        for result in results:
            formatted.append(
                f"📄 {result['file']}:{result['line_number']}\n"
                f"   {result['content']}\n"
            )
        
        return "\n".join(formatted)
    
    def _generate_search_patterns(self, query: str) -> List[str]:
        """Generate search patterns from query."""
        # Extract key terms
        words = query.lower().split()
        
        # Filter out common words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for'}
        key_words = [w for w in words if w not in stop_words and len(w) > 2]
        
        # Generate patterns
        patterns = []
        patterns.extend(key_words)  # Individual words
        
        # Add phrases if query is multi-word
        if len(key_words) > 1:
            patterns.append(" ".join(key_words))  # Full phrase
            # Add bigrams
            for i in range(len(key_words) - 1):
                patterns.append(f"{key_words[i]}.*{key_words[i+1]}")
        
        return patterns
    
    async def _extract_relevant_sections(self, content: str, focus: str) -> str:
        """Extract only relevant sections from content."""
        
        lines = content.split('\n')
        relevant_lines = []
        patterns = self._generate_search_patterns(focus)
        
        # Find relevant sections
        in_relevant_section = False
        section_buffer = []
        
        for line in lines:
            # Check if line matches any pattern
            is_relevant = any(re.search(pattern, line, re.IGNORECASE) for pattern in patterns)
            
            if is_relevant:
                in_relevant_section = True
                section_buffer.append(line)
            elif in_relevant_section:
                # Include a few lines after relevant content
                section_buffer.append(line)
                if len(section_buffer) > 5:  # Limit context
                    relevant_lines.extend(section_buffer)
                    relevant_lines.append("...")
                    section_buffer = []
                    in_relevant_section = False
        
        # Add any remaining buffer
        if section_buffer:
            relevant_lines.extend(section_buffer)
        
        return "\n".join(relevant_lines) if relevant_lines else content[:5000]
    
    def _is_relevant_to_agent(self, entry: ContextEntry, agent_name: str) -> bool:
        """Determine if context entry is relevant to specific agent."""
        
        # Agent-specific relevance rules
        relevance_map = {
            "product": [ContentType.SPECIFICATION, ContentType.TASK, ContentType.DECISION],
            "builder": [ContentType.CODE, ContentType.SPECIFICATION, ContentType.STANDARD],
            "testing": [ContentType.TEST, ContentType.SPECIFICATION, ContentType.CODE],
            "security": [ContentType.CODE, ContentType.STANDARD, ContentType.DOCUMENTATION],
            "ux": [ContentType.SPECIFICATION, ContentType.DOCUMENTATION, ContentType.STANDARD]
        }
        
        agent_content_types = relevance_map.get(agent_name.lower(), [])
        return entry.content_type in agent_content_types
    
    async def _save_to_knowledge_graph(self, entry: ContextEntry):
        """Save context entry to knowledge graph."""
        
        try:
            if not self.knowledge_graph.driver:
                await self.knowledge_graph.connect()
            
            node = KnowledgeNode(
                id=entry.id,
                type=NodeType.AGENT_MEMORY,
                properties={
                    "content_type": entry.content_type.value,
                    "source": entry.source,
                    "content_hash": entry.hash,
                    "extraction_strategy": entry.metadata.get("extraction_strategy", ""),
                    "query": entry.metadata.get("query", "")
                },
                created_at=entry.timestamp,
                updated_at=entry.timestamp,
                agent_source="context_manager",
                project_id=self.project_id
            )
            
            await self.knowledge_graph.create_node(node)
            
        except Exception as e:
            # Log but don't fail
            print(f"Failed to save to knowledge graph: {e}")