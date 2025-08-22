"""
Enhanced Base Agent for Archon with RAG, KG, and Memory Integration
Extends the existing base agent with advanced capabilities
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import asyncio
import httpx
from supabase import Client
from .rag_router import RAGRouter, QueryType
from .hallucination_checker import HallucinationChecker
from ..base_agent import BaseAgent

class EnhancedBaseAgent(BaseAgent):
    """Enhanced base agent with RAG, KG, and memory capabilities"""
    
    def __init__(self, 
                 role: str,
                 supabase: Client,
                 rag_url: str = "http://crawl4ai-rag:8053",
                 graphiti_url: str = "http://graphiti:8054"):
        super().__init__()
        self.role = role
        self.supabase = supabase
        self.rag_url = rag_url
        self.graphiti_url = graphiti_url
        
        # Initialize enhanced capabilities
        self.router = RAGRouter()
        self.hallucination_checker = HallucinationChecker(rag_url)
        self.client = httpx.AsyncClient(timeout=30.0)
        
        # Agent memory configuration
        self.memory_retention_days = 30
        self.max_memory_entries = 1000
    
    async def intelligent_query(self, 
                               query: str, 
                               route: Optional[str] = None,
                               match_count: int = 5) -> Dict[str, Any]:
        """Perform intelligent query with automatic routing"""
        
        # Determine routing strategy
        if route is None:
            routing_decision = self.router.route_query(query)
            route = routing_decision.query_type.value
            reasoning = routing_decision.reasoning
        else:
            reasoning = f"Manual route selection: {route}"
        
        try:
            # Execute based on route
            if route in ["vector", "hybrid"]:
                response = await self.client.post(
                    f"{self.rag_url}/perform_rag_query",
                    json={
                        "query": query,
                        "match_count": match_count,
                        "use_reranking": True
                    }
                )
                
                if response.status_code == 200:
                    results = response.json()
                else:
                    results = {"matches": [], "error": response.text}
            
            elif route == "graph":
                # Convert query to Cypher if needed
                cypher_query = await self._generate_cypher_query(query)
                
                response = await self.client.post(
                    f"{self.rag_url}/kg/query_knowledge_graph",
                    json={"query": cypher_query}
                )
                
                if response.status_code == 200:
                    results = response.json()
                else:
                    results = {"records": [], "error": response.text}
            
            # Save query routing decision for learning
            await self._save_routing_decision(query, route, reasoning)
            
            return {
                "route": route,
                "reasoning": reasoning,
                "results": results,
                "success": True
            }
            
        except Exception as e:
            return {
                "route": route,
                "reasoning": reasoning,
                "results": {},
                "success": False,
                "error": str(e)
            }
    
    async def save_to_graph_memory(self, 
                                  entity_type: str,
                                  entity_data: Dict[str, Any],
                                  relations: List[Dict] = None) -> bool:
        """Save structured data to agent's graph memory"""
        
        try:
            memory_data = {
                "agent_role": self.role,
                "entity_type": entity_type,
                "entity_data": entity_data,
                "relations": relations or [],
                "metadata": {
                    "created_at": datetime.utcnow().isoformat(),
                    "session_id": getattr(self, 'session_id', 'unknown')
                }
            }
            
            # Save to Supabase
            await self.supabase.table("agent_graph_memories").insert({
                "role": self.role,
                "entity_type": entity_type,
                "entity_id": entity_data.get("id", f"{entity_type}_{datetime.utcnow().timestamp()}"),
                "entity_data": entity_data,
                "relations": relations or [],
                "created_at": datetime.utcnow().isoformat()
            }).execute()
            
            # Also save to Graphiti if available
            try:
                response = await self.client.post(
                    f"{self.graphiti_url}/save_memory",
                    json=memory_data
                )
                graphiti_success = response.status_code == 200
            except:
                graphiti_success = False
            
            return True
            
        except Exception as e:
            print(f"Failed to save graph memory: {e}")
            return False
    
    async def query_graph_memory(self, 
                                query: str,
                                entity_types: List[str] = None,
                                limit: int = 10) -> List[Dict]:
        """Query agent's graph memory"""
        
        try:
            # Query Supabase first
            supabase_query = self.supabase.table("agent_graph_memories")\
                .select("*")\
                .eq("role", self.role)\
                .order("created_at", desc=True)\
                .limit(limit)
            
            if entity_types:
                supabase_query = supabase_query.in_("entity_type", entity_types)
            
            result = await supabase_query.execute()
            memories = result.data or []
            
            # Enhance with Graphiti query if available
            try:
                response = await self.client.post(
                    f"{self.graphiti_url}/query_memory",
                    json={
                        "agent_role": self.role,
                        "query": query,
                        "entity_types": entity_types or [],
                        "limit": limit
                    }
                )
                
                if response.status_code == 200:
                    graphiti_memories = response.json().get("memories", [])
                    # Merge results (simple approach - could be more sophisticated)
                    memories.extend(graphiti_memories[:max(0, limit - len(memories))])
            except:
                pass  # Continue with Supabase results only
            
            return memories
            
        except Exception as e:
            print(f"Failed to query graph memory: {e}")
            return []
    
    async def validate_code_with_kg(self, 
                                   file_path: str,
                                   code: str,
                                   repo_graph_id: Optional[str] = None) -> Dict:
        """Validate code against knowledge graph to prevent hallucinations"""
        
        check_result = await self.hallucination_checker.check_code(
            file_path=file_path,
            code=code,
            repo_graph_id=repo_graph_id
        )
        
        # Save validation result
        await self.supabase.table("hallucination_checks").insert({
            "file_path": file_path,
            "check_type": "pre_validation",
            "detected_issue": str([issue.message for issue in check_result.issues]),
            "severity": "critical" if not check_result.passed else "low",
            "graph_validation": {"graph_validated": check_result.graph_validated},
            "resolved": check_result.passed
        }).execute()
        
        return {
            "passed": check_result.passed,
            "issues": [issue.__dict__ for issue in check_result.issues],
            "graph_validated": check_result.graph_validated,
            "execution_time_ms": check_result.execution_time_ms
        }
    
    async def checkpoint_phase(self, 
                              phase: str,
                              summary: str,
                              context: Dict = None) -> None:
        """Save a checkpoint for the current phase"""
        
        checkpoint_data = {
            "role": self.role,
            "phase": phase,
            "summary": summary,
            "context": context or {},
            "created_at": datetime.utcnow().isoformat()
        }
        
        # Save to Supabase
        await self.supabase.table("agent_checkpoints").insert(checkpoint_data).execute()
        
        # Also save to graph memory for richer context
        await self.save_to_graph_memory(
            entity_type="checkpoint",
            entity_data={
                "phase": phase,
                "summary": summary,
                "context": context or {}
            },
            relations=[
                {"type": "BELONGS_TO_PHASE", "target": phase}
            ]
        )
    
    async def add_finding(self, 
                         kind: str,
                         severity: str,
                         title: str,
                         description: str = None,
                         payload: Dict = None) -> None:
        """Record a finding (issue, recommendation, observation)"""
        
        finding_data = {
            "role": self.role,
            "kind": kind,
            "severity": severity,
            "title": title,
            "description": description,
            "payload": payload or {},
            "resolved": False,
            "created_at": datetime.utcnow().isoformat()
        }
        
        # Save to Supabase
        await self.supabase.table("agent_findings").insert(finding_data).execute()
        
        # Save to graph memory for context
        await self.save_to_graph_memory(
            entity_type="finding",
            entity_data=finding_data,
            relations=[
                {"type": "HAS_SEVERITY", "target": severity},
                {"type": "OF_KIND", "target": kind}
            ]
        )
    
    async def get_similar_past_work(self, 
                                   current_task: str,
                                   limit: int = 5) -> List[Dict]:
        """Find similar past work using memory and RAG"""
        
        # Query graph memory for similar patterns
        memory_results = await self.query_graph_memory(
            query=current_task,
            entity_types=["decision", "solution", "pattern"],
            limit=limit
        )
        
        # Enhance with RAG search for broader context
        rag_result = await self.intelligent_query(
            query=f"similar to: {current_task}",
            match_count=3
        )
        
        return {
            "memory_matches": memory_results,
            "rag_matches": rag_result.get("results", {}).get("matches", []),
            "total_found": len(memory_results) + len(rag_result.get("results", {}).get("matches", []))
        }
    
    async def _generate_cypher_query(self, natural_query: str) -> str:
        """Generate Cypher query from natural language (simplified)"""
        
        # This is a simplified approach - in practice, you'd use an LLM
        # to convert natural language to Cypher
        
        query_lower = natural_query.lower()
        
        if "class" in query_lower and "method" in query_lower:
            return """
            MATCH (c:Class)-[:HAS_METHOD]->(m:Method)
            WHERE c.name CONTAINS $keyword OR m.name CONTAINS $keyword
            RETURN c, m
            LIMIT 10
            """
        elif "function" in query_lower:
            return """
            MATCH (f:Function)
            WHERE f.name CONTAINS $keyword
            RETURN f
            LIMIT 10
            """
        elif "import" in query_lower or "dependency" in query_lower:
            return """
            MATCH (m:Module)-[:IMPORTS]->(d:Module)
            WHERE m.name CONTAINS $keyword OR d.name CONTAINS $keyword
            RETURN m, d
            LIMIT 10
            """
        else:
            # Generic node search
            return """
            MATCH (n)
            WHERE n.name CONTAINS $keyword OR n.description CONTAINS $keyword
            RETURN n
            LIMIT 10
            """
    
    async def _save_routing_decision(self, 
                                   query: str,
                                   route: str,
                                   reasoning: str) -> None:
        """Save routing decision for learning and optimization"""
        
        try:
            await self.supabase.table("query_routes").insert({
                "query": query[:500],  # Truncate for storage
                "route_type": route,
                "reasoning": reasoning,
                "created_at": datetime.utcnow().isoformat()
            }).execute()
        except Exception as e:
            print(f"Failed to save routing decision: {e}")
    
    async def cleanup_old_memories(self) -> int:
        """Clean up old memories based on retention policy"""
        
        try:
            cutoff_date = datetime.utcnow().timestamp() - (self.memory_retention_days * 24 * 60 * 60)
            
            # Delete old memories
            result = await self.supabase.table("agent_graph_memories")\
                .delete()\
                .eq("role", self.role)\
                .lt("created_at", datetime.fromtimestamp(cutoff_date).isoformat())\
                .execute()
            
            return len(result.data) if result.data else 0
            
        except Exception as e:
            print(f"Failed to cleanup memories: {e}")
            return 0
    
    async def close(self):
        """Clean up resources"""
        await self.client.aclose()