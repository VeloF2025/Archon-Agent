"""
RAG Query Router for Archon Enhanced Agent System
Intelligently routes queries between vector search and knowledge graph
"""

from typing import Dict, Optional
from enum import Enum
import re
from dataclasses import dataclass

class QueryType(Enum):
    VECTOR = "vector"
    GRAPH = "graph" 
    HYBRID = "hybrid"

@dataclass
class RoutingDecision:
    query_type: QueryType
    reasoning: str
    confidence: float

class RAGRouter:
    """Intelligent routing between vector and graph queries for Archon agents"""
    
    # Patterns that suggest graph queries (structure, relationships, validation)
    GRAPH_PATTERNS = [
        r'\b(class|function|method|module|import|api|interface)\b',
        r'\b(relationship|depends on|uses|calls|inherits|extends)\b',
        r'\b(entity|structure|architecture|flow|diagram)\b',
        r'\b(validate|check|verify|ensure)\s+\w+\s+(exists?|defined)',
        r'\b(find|locate|identify)\s+(class|function|method|module)',
        r'\b(which\s+(class|function|module))',
    ]
    
    # Patterns that suggest vector/semantic queries (concepts, examples, how-to)
    VECTOR_PATTERNS = [
        r'\b(how to|example|tutorial|guide|best practice)\b',
        r'\b(similar|like|related|about|explain)\b',
        r'\b(implement|create|build|develop|write)\b',
        r'\b(snippet|code|sample|template|boilerplate)\b',
        r'\b(pattern|approach|strategy|technique)\b',
        r'\b(why|when|what|where)\b',
    ]
    
    @classmethod
    def route_query(cls, query: str) -> RoutingDecision:
        """Determine optimal query routing for Archon agents"""
        query_lower = query.lower()
        
        # Count pattern matches
        graph_score = sum(1 for pattern in cls.GRAPH_PATTERNS 
                         if re.search(pattern, query_lower))
        vector_score = sum(1 for pattern in cls.VECTOR_PATTERNS 
                          if re.search(pattern, query_lower))
        
        total_score = graph_score + vector_score
        
        # Determine routing with confidence calculation
        if graph_score > vector_score and graph_score > 0:
            return RoutingDecision(
                query_type=QueryType.GRAPH,
                reasoning=f"Query contains {graph_score} graph structure indicators",
                confidence=graph_score / max(total_score, 1)
            )
        elif vector_score > graph_score and vector_score > 0:
            return RoutingDecision(
                query_type=QueryType.VECTOR,
                reasoning=f"Query contains {vector_score} semantic search indicators", 
                confidence=vector_score / max(total_score, 1)
            )
        else:
            # Use hybrid for uncertain cases or equal scores
            return RoutingDecision(
                query_type=QueryType.HYBRID,
                reasoning="Query benefits from both vector and graph search",
                confidence=0.5
            )
    
    @classmethod
    def should_use_graph_for_validation(cls, query: str) -> bool:
        """Quick check if query requires graph validation (for hallucination checking)"""
        validation_patterns = [
            r'\b(exists?|defined|available|valid)\b',
            r'\b(import|class|function|method|module)\b',
            r'\b(check|verify|validate)\b'
        ]
        
        query_lower = query.lower()
        return any(re.search(pattern, query_lower) for pattern in validation_patterns)