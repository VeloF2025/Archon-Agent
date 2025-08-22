"""
Neo4j Knowledge Graph Integration for Archon Agents

Provides knowledge graph storage and querying capabilities for:
- Agent memory persistence
- Relationship mapping between concepts
- Semantic search with graph traversal
- Hallucination prevention through fact validation
- Cross-agent knowledge sharing
"""

import asyncio
import json
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any, Union, Tuple
from neo4j import AsyncGraphDatabase, AsyncDriver
from neo4j.exceptions import Neo4jError
import logging

from ..common.enhanced_base import EnhancedBaseAgent


logger = logging.getLogger(__name__)


class NodeType(Enum):
    """Knowledge graph node types."""
    CONCEPT = "Concept"
    CODE_PATTERN = "CodePattern"
    REQUIREMENT = "Requirement"
    IMPLEMENTATION = "Implementation"
    TEST_CASE = "TestCase"
    SECURITY_RULE = "SecurityRule"
    PERFORMANCE_METRIC = "PerformanceMetric"
    DESIGN_PATTERN = "DesignPattern"
    ERROR_PATTERN = "ErrorPattern"
    BEST_PRACTICE = "BestPractice"
    PROJECT_STANDARD = "ProjectStandard"
    AGENT_MEMORY = "AgentMemory"


class RelationType(Enum):
    """Knowledge graph relationship types."""
    IMPLEMENTS = "IMPLEMENTS"
    REQUIRES = "REQUIRES"
    VALIDATES = "VALIDATES"
    CONFLICTS_WITH = "CONFLICTS_WITH"
    DEPENDS_ON = "DEPENDS_ON"
    RELATED_TO = "RELATED_TO"
    SUPERSEDES = "SUPERSEDES"
    GENERATED_BY = "GENERATED_BY"
    VALIDATED_BY = "VALIDATED_BY"
    USED_IN = "USED_IN"
    LEARNED_FROM = "LEARNED_FROM"
    ENFORCES = "ENFORCES"


@dataclass
class KnowledgeNode:
    """Represents a node in the knowledge graph."""
    id: str
    type: NodeType
    properties: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    agent_source: str
    project_id: str
    confidence_score: float = 1.0
    validation_status: str = "unvalidated"


@dataclass
class KnowledgeRelationship:
    """Represents a relationship between nodes."""
    source_id: str
    target_id: str
    type: RelationType
    properties: Dict[str, Any]
    created_at: datetime
    agent_source: str
    confidence_score: float = 1.0


@dataclass
class GraphQuery:
    """Structured graph query with validation."""
    cypher: str
    parameters: Dict[str, Any]
    max_depth: int = 3
    limit: int = 100
    return_relationships: bool = True


class Neo4jKnowledgeGraph:
    """
    Neo4j integration for Archon's knowledge graph.
    
    Provides persistent graph storage for:
    - Agent memories and learnings
    - Code patterns and best practices
    - Project standards and requirements
    - Relationship mapping between concepts
    """
    
    def __init__(
        self,
        uri: str = "bolt://localhost:7687",
        username: str = "neo4j",
        password: str = "archon-kg-2024"
    ):
        self.uri = uri
        self.username = username
        self.password = password
        self.driver: Optional[AsyncDriver] = None
        
    async def connect(self):
        """Establish connection to Neo4j database."""
        try:
            self.driver = AsyncGraphDatabase.driver(
                self.uri,
                auth=(self.username, self.password),
                max_connection_lifetime=3600,
                max_connection_pool_size=50
            )
            
            # Verify connection
            async with self.driver.session() as session:
                result = await session.run("RETURN 1 as connected")
                record = await result.single()
                if record["connected"] == 1:
                    logger.info("Successfully connected to Neo4j")
                    
            # Create indexes for performance
            await self._create_indexes()
            
        except Neo4jError as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise
    
    async def disconnect(self):
        """Close Neo4j connection."""
        if self.driver:
            await self.driver.close()
    
    async def _create_indexes(self):
        """Create database indexes for performance."""
        indexes = [
            "CREATE INDEX IF NOT EXISTS FOR (n:Concept) ON (n.id)",
            "CREATE INDEX IF NOT EXISTS FOR (n:CodePattern) ON (n.pattern_name)",
            "CREATE INDEX IF NOT EXISTS FOR (n:Requirement) ON (n.requirement_id)",
            "CREATE INDEX IF NOT EXISTS FOR (n:Implementation) ON (n.file_path)",
            "CREATE INDEX IF NOT EXISTS FOR (n:TestCase) ON (n.test_name)",
            "CREATE INDEX IF NOT EXISTS FOR (n:SecurityRule) ON (n.rule_id)",
            "CREATE INDEX IF NOT EXISTS FOR (n:AgentMemory) ON (n.agent_name)",
            "CREATE INDEX IF NOT EXISTS FOR (n:ProjectStandard) ON (n.project_id)",
            "CREATE FULLTEXT INDEX conceptSearch IF NOT EXISTS FOR (n:Concept) ON EACH [n.name, n.description]",
            "CREATE FULLTEXT INDEX codeSearch IF NOT EXISTS FOR (n:CodePattern) ON EACH [n.code, n.description]"
        ]
        
        async with self.driver.session() as session:
            for index_query in indexes:
                try:
                    await session.run(index_query)
                except Neo4jError as e:
                    logger.warning(f"Index creation warning: {e}")
    
    async def create_node(self, node: KnowledgeNode) -> str:
        """Create a new node in the knowledge graph."""
        query = f"""
        CREATE (n:{node.type.value} {{
            id: $id,
            created_at: $created_at,
            updated_at: $updated_at,
            agent_source: $agent_source,
            project_id: $project_id,
            confidence_score: $confidence_score,
            validation_status: $validation_status
        }})
        """
        
        # Add dynamic properties
        for key, value in node.properties.items():
            query = query[:-3] + f", {key}: ${key}\n}}}}"
        
        query += " RETURN n.id as node_id"
        
        parameters = {
            "id": node.id,
            "created_at": node.created_at.isoformat(),
            "updated_at": node.updated_at.isoformat(),
            "agent_source": node.agent_source,
            "project_id": node.project_id,
            "confidence_score": node.confidence_score,
            "validation_status": node.validation_status,
            **node.properties
        }
        
        async with self.driver.session() as session:
            result = await session.run(query, parameters)
            record = await result.single()
            return record["node_id"]
    
    async def create_relationship(self, relationship: KnowledgeRelationship) -> bool:
        """Create a relationship between nodes."""
        query = f"""
        MATCH (source {{id: $source_id}})
        MATCH (target {{id: $target_id}})
        CREATE (source)-[r:{relationship.type.value} {{
            created_at: $created_at,
            agent_source: $agent_source,
            confidence_score: $confidence_score
        }}]->(target)
        """
        
        # Add dynamic properties
        for key, value in relationship.properties.items():
            query = query[:-10] + f", {key}: ${key}\n}}]->(target)"
        
        query += " RETURN r"
        
        parameters = {
            "source_id": relationship.source_id,
            "target_id": relationship.target_id,
            "created_at": relationship.created_at.isoformat(),
            "agent_source": relationship.agent_source,
            "confidence_score": relationship.confidence_score,
            **relationship.properties
        }
        
        try:
            async with self.driver.session() as session:
                result = await session.run(query, parameters)
                return await result.single() is not None
        except Neo4jError as e:
            logger.error(f"Failed to create relationship: {e}")
            return False
    
    async def find_related_concepts(
        self,
        concept_id: str,
        relationship_types: List[RelationType],
        max_depth: int = 3
    ) -> List[Dict[str, Any]]:
        """Find concepts related through specified relationships."""
        
        relationship_filter = "|".join([rt.value for rt in relationship_types])
        
        query = f"""
        MATCH path = (start {{id: $concept_id}})-[:{relationship_filter}*1..{max_depth}]-(related)
        RETURN DISTINCT related, 
               length(path) as distance,
               [r in relationships(path) | type(r)] as relationship_chain
        ORDER BY distance
        LIMIT 50
        """
        
        async with self.driver.session() as session:
            result = await session.run(query, {"concept_id": concept_id})
            concepts = []
            
            async for record in result:
                concepts.append({
                    "node": dict(record["related"]),
                    "distance": record["distance"],
                    "relationship_chain": record["relationship_chain"]
                })
            
            return concepts
    
    async def validate_fact_with_graph(
        self,
        fact: str,
        context: Dict[str, Any]
    ) -> Tuple[bool, float, List[str]]:
        """Validate a fact against the knowledge graph."""
        
        # Search for supporting evidence
        query = """
        CALL db.index.fulltext.queryNodes('conceptSearch', $search_term)
        YIELD node, score
        WHERE score > 0.5
        MATCH (node)-[:VALIDATES|SUPPORTS|CONFIRMS]-(evidence)
        RETURN node, evidence, score
        ORDER BY score DESC
        LIMIT 10
        """
        
        async with self.driver.session() as session:
            result = await session.run(query, {"search_term": fact})
            
            supporting_evidence = []
            confidence_scores = []
            
            async for record in result:
                supporting_evidence.append({
                    "node": dict(record["node"]),
                    "evidence": dict(record["evidence"]),
                    "relevance_score": record["score"]
                })
                confidence_scores.append(record["score"])
            
            # Calculate validation results
            is_valid = len(supporting_evidence) > 0
            confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.0
            evidence_sources = [e["node"].get("id", "unknown") for e in supporting_evidence]
            
            return is_valid, confidence, evidence_sources
    
    async def store_agent_memory(
        self,
        agent_name: str,
        memory_type: str,
        content: Dict[str, Any],
        project_id: str
    ) -> str:
        """Store agent memory in the knowledge graph."""
        
        memory_node = KnowledgeNode(
            id=f"memory_{agent_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            type=NodeType.AGENT_MEMORY,
            properties={
                "agent_name": agent_name,
                "memory_type": memory_type,
                "content": json.dumps(content),
                "timestamp": datetime.now().isoformat()
            },
            created_at=datetime.now(),
            updated_at=datetime.now(),
            agent_source=agent_name,
            project_id=project_id
        )
        
        return await self.create_node(memory_node)
    
    async def retrieve_agent_memories(
        self,
        agent_name: str,
        memory_type: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Retrieve agent memories from the knowledge graph."""
        
        query = """
        MATCH (m:AgentMemory {agent_name: $agent_name})
        """
        
        if memory_type:
            query += " WHERE m.memory_type = $memory_type"
        
        query += """
        RETURN m
        ORDER BY m.timestamp DESC
        LIMIT $limit
        """
        
        parameters = {
            "agent_name": agent_name,
            "limit": limit
        }
        
        if memory_type:
            parameters["memory_type"] = memory_type
        
        async with self.driver.session() as session:
            result = await session.run(query, parameters)
            memories = []
            
            async for record in result:
                memory_data = dict(record["m"])
                if "content" in memory_data:
                    memory_data["content"] = json.loads(memory_data["content"])
                memories.append(memory_data)
            
            return memories
    
    async def find_code_patterns(
        self,
        pattern_query: str,
        language: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Find code patterns in the knowledge graph."""
        
        query = """
        CALL db.index.fulltext.queryNodes('codeSearch', $pattern_query)
        YIELD node, score
        WHERE score > 0.3
        """
        
        if language:
            query += " AND node.language = $language"
        
        query += """
        OPTIONAL MATCH (node)-[:USED_IN]-(project:ProjectStandard)
        OPTIONAL MATCH (node)-[:VALIDATED_BY]-(validation:TestCase)
        RETURN node, 
               collect(DISTINCT project.project_id) as used_in_projects,
               collect(DISTINCT validation.test_name) as validated_by,
               score
        ORDER BY score DESC
        LIMIT 20
        """
        
        parameters = {
            "pattern_query": pattern_query
        }
        
        if language:
            parameters["language"] = language
        
        async with self.driver.session() as session:
            result = await session.run(query, parameters)
            patterns = []
            
            async for record in result:
                patterns.append({
                    "pattern": dict(record["node"]),
                    "used_in_projects": record["used_in_projects"],
                    "validated_by": record["validated_by"],
                    "relevance_score": record["score"]
                })
            
            return patterns
    
    async def get_project_standards(
        self,
        project_id: str
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Get all standards and rules for a project."""
        
        query = """
        MATCH (standard:ProjectStandard {project_id: $project_id})
        OPTIONAL MATCH (standard)-[:ENFORCES]-(rule)
        OPTIONAL MATCH (standard)-[:REQUIRES]-(requirement)
        OPTIONAL MATCH (standard)-[:VALIDATES]-(test)
        RETURN standard,
               collect(DISTINCT rule) as rules,
               collect(DISTINCT requirement) as requirements,
               collect(DISTINCT test) as tests
        """
        
        async with self.driver.session() as session:
            result = await session.run(query, {"project_id": project_id})
            
            standards = {
                "standards": [],
                "rules": [],
                "requirements": [],
                "tests": []
            }
            
            async for record in result:
                standards["standards"].append(dict(record["standard"]))
                standards["rules"].extend([dict(r) for r in record["rules"] if r])
                standards["requirements"].extend([dict(r) for r in record["requirements"] if r])
                standards["tests"].extend([dict(t) for t in record["tests"] if t])
            
            return standards
    
    async def detect_conflicts(
        self,
        node_id: str
    ) -> List[Dict[str, Any]]:
        """Detect conflicts with existing knowledge."""
        
        query = """
        MATCH (node {id: $node_id})
        MATCH (node)-[:CONFLICTS_WITH]-(conflict)
        RETURN conflict,
               conflict.severity as severity,
               conflict.resolution as resolution
        ORDER BY severity DESC
        """
        
        async with self.driver.session() as session:
            result = await session.run(query, {"node_id": node_id})
            conflicts = []
            
            async for record in result:
                conflicts.append({
                    "conflicting_node": dict(record["conflict"]),
                    "severity": record["severity"],
                    "resolution": record["resolution"]
                })
            
            return conflicts
    
    async def update_confidence_scores(
        self,
        node_id: str,
        new_confidence: float,
        reason: str
    ) -> bool:
        """Update confidence score for a node based on validation."""
        
        query = """
        MATCH (n {id: $node_id})
        SET n.confidence_score = $new_confidence,
            n.validation_status = $validation_status,
            n.validation_reason = $reason,
            n.updated_at = $updated_at
        RETURN n
        """
        
        validation_status = "validated" if new_confidence > 0.8 else "low_confidence"
        
        try:
            async with self.driver.session() as session:
                result = await session.run(query, {
                    "node_id": node_id,
                    "new_confidence": new_confidence,
                    "validation_status": validation_status,
                    "reason": reason,
                    "updated_at": datetime.now().isoformat()
                })
                return await result.single() is not None
        except Neo4jError as e:
            logger.error(f"Failed to update confidence score: {e}")
            return False
    
    async def execute_custom_query(
        self,
        query: GraphQuery
    ) -> List[Dict[str, Any]]:
        """Execute a custom Cypher query with validation."""
        
        # Basic query validation (prevent destructive operations)
        forbidden_keywords = ["DELETE", "REMOVE", "DROP", "DETACH"]
        if any(keyword in query.cypher.upper() for keyword in forbidden_keywords):
            raise ValueError("Destructive operations are not allowed in custom queries")
        
        async with self.driver.session() as session:
            result = await session.run(query.cypher, query.parameters)
            
            results = []
            async for record in result:
                results.append(dict(record))
            
            return results[:query.limit]
    
    async def get_graph_statistics(self) -> Dict[str, Any]:
        """Get statistics about the knowledge graph."""
        
        query = """
        MATCH (n)
        WITH labels(n) as node_labels, count(n) as node_count
        WITH collect({labels: node_labels, count: node_count}) as nodes
        
        MATCH ()-[r]->()
        WITH nodes, type(r) as rel_type, count(r) as rel_count
        WITH nodes, collect({type: rel_type, count: rel_count}) as relationships
        
        MATCH (n)
        RETURN nodes,
               relationships,
               sum([item in nodes | item.count]) as total_nodes,
               sum([item in relationships | item.count]) as total_relationships
        """
        
        async with self.driver.session() as session:
            result = await session.run(query)
            record = await result.single()
            
            if record:
                return {
                    "node_statistics": record["nodes"],
                    "relationship_statistics": record["relationships"],
                    "total_nodes": record["total_nodes"],
                    "total_relationships": record["total_relationships"]
                }
            
            return {
                "node_statistics": [],
                "relationship_statistics": [],
                "total_nodes": 0,
                "total_relationships": 0
            }