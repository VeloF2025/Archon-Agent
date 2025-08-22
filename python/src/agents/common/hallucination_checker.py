"""
Hallucination Checker for Archon Enhanced Agent System
Validates generated code against knowledge graph and repository structure
"""

import ast
import re
from typing import Dict, List, Set, Optional, Any
from pathlib import Path
from dataclasses import dataclass
import httpx
import asyncio

@dataclass
class HallucinationIssue:
    type: str
    severity: str  # 'critical', 'high', 'medium', 'low'
    entity: str
    message: str
    line: Optional[int] = None
    suggestion: Optional[str] = None

@dataclass 
class HallucinationCheck:
    file_path: str
    passed: bool
    issues: List[HallucinationIssue]
    graph_validated: bool
    execution_time_ms: int

class HallucinationChecker:
    """Validates generated code against Archon knowledge graph to prevent hallucinations"""
    
    def __init__(self, kg_url: str = "http://crawl4ai-rag:8053"):
        self.kg_url = kg_url
        self.client = httpx.AsyncClient(timeout=30.0)
        
        # Known safe modules in Archon ecosystem
        self.known_safe_modules = {
            # Python standard library
            'os', 'sys', 'json', 'typing', 'asyncio', 'pathlib', 'datetime',
            'dataclasses', 'enum', 're', 'uuid', 'time', 'traceback',
            
            # Archon dependencies
            'fastapi', 'pydantic', 'httpx', 'supabase', 'uvicorn',
            'pydanticai', 'socketio', 'neo4j', 'openai',
            
            # Testing and development
            'pytest', 'unittest', 'mock', 'logging'
        }
    
    async def check_code(self, 
                        file_path: str, 
                        code: str,
                        repo_graph_id: Optional[str] = None) -> HallucinationCheck:
        """Check code for hallucinations against knowledge graph"""
        
        start_time = asyncio.get_event_loop().time()
        issues = []
        
        # Parse Python code
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            execution_time_ms = int((asyncio.get_event_loop().time() - start_time) * 1000)
            return HallucinationCheck(
                file_path=file_path,
                passed=False,
                issues=[HallucinationIssue(
                    type="syntax_error",
                    severity="critical", 
                    entity=file_path,
                    message=f"Syntax error: {e.msg}",
                    line=e.lineno,
                    suggestion="Fix syntax error before proceeding"
                )],
                graph_validated=False,
                execution_time_ms=execution_time_ms
            )
        
        # Extract code elements
        imports = self._extract_imports(tree)
        classes = self._extract_classes(tree)
        functions = self._extract_functions(tree)
        method_calls = self._extract_method_calls(tree)
        
        # Check imports against known modules
        issues.extend(self._check_imports(imports))
        
        # Check for common hallucination patterns
        issues.extend(self._check_common_patterns(code))
        
        # Validate against knowledge graph if available
        graph_validated = False
        if repo_graph_id:
            try:
                graph_issues = await self._validate_against_graph(
                    repo_graph_id, imports, classes, functions, method_calls
                )
                issues.extend(graph_issues)
                graph_validated = True
            except Exception as e:
                issues.append(HallucinationIssue(
                    type="graph_validation_error",
                    severity="medium",
                    entity="knowledge_graph",
                    message=f"Failed to validate against KG: {str(e)}",
                    suggestion="Graph validation unavailable, proceeding with basic checks"
                ))
        
        # Check for Archon-specific patterns
        issues.extend(self._check_archon_patterns(code, file_path))
        
        # Determine if check passed
        critical_issues = [i for i in issues if i.severity == "critical"]
        passed = len(critical_issues) == 0
        
        execution_time_ms = int((asyncio.get_event_loop().time() - start_time) * 1000)
        
        return HallucinationCheck(
            file_path=file_path,
            passed=passed,
            issues=issues,
            graph_validated=graph_validated,
            execution_time_ms=execution_time_ms
        )
    
    def _extract_imports(self, tree: ast.AST) -> Set[str]:
        """Extract all imports from AST"""
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.add(alias.name.split('.')[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports.add(node.module.split('.')[0])
        return imports
    
    def _extract_classes(self, tree: ast.AST) -> Set[str]:
        """Extract all class names from AST"""
        return {node.name for node in ast.walk(tree) 
                if isinstance(node, ast.ClassDef)}
    
    def _extract_functions(self, tree: ast.AST) -> Set[str]:
        """Extract all function names from AST"""
        return {node.name for node in ast.walk(tree) 
                if isinstance(node, ast.FunctionDef)}
    
    def _extract_method_calls(self, tree: ast.AST) -> Set[str]:
        """Extract method calls that might be hallucinated"""
        method_calls = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Attribute):
                    method_calls.add(node.func.attr)
        return method_calls
    
    def _check_imports(self, imports: Set[str]) -> List[HallucinationIssue]:
        """Check imports against known safe modules"""
        issues = []
        
        for imp in imports:
            if imp not in self.known_safe_modules:
                # Check if it's an Archon internal import
                if imp.startswith('src.') or imp.startswith('archon.'):
                    continue
                
                issues.append(HallucinationIssue(
                    type="unknown_import",
                    severity="medium",
                    entity=imp,
                    message=f"Import '{imp}' not in known safe modules",
                    suggestion=f"Verify '{imp}' is available or add to requirements"
                ))
        
        return issues
    
    def _check_common_patterns(self, code: str) -> List[HallucinationIssue]:
        """Check for common hallucination patterns"""
        issues = []
        
        # Check for placeholder comments
        placeholder_matches = re.findall(r'#\s*(TODO|FIXME|XXX|HACK|PLACEHOLDER)', code, re.IGNORECASE)
        if placeholder_matches:
            issues.append(HallucinationIssue(
                type="incomplete_implementation",
                severity="low",
                entity="placeholders",
                message=f"Found {len(placeholder_matches)} placeholder comments",
                suggestion="Replace placeholders with actual implementation"
            ))
        
        # Check for pass-only functions
        pass_functions = re.findall(r'def\s+(\w+)\([^)]*\):\s*pass', code)
        if pass_functions:
            issues.append(HallucinationIssue(
                type="stub_function",
                severity="medium",
                entity=str(pass_functions),
                message=f"Found {len(pass_functions)} stub functions with only 'pass'",
                suggestion="Implement function bodies or add proper documentation"
            ))
        
        # Check for hardcoded URLs/secrets
        url_pattern = r'https?://[^\s"\'\n]+'
        urls = re.findall(url_pattern, code)
        if urls:
            issues.append(HallucinationIssue(
                type="hardcoded_url",
                severity="low",
                entity=str(urls),
                message=f"Found {len(urls)} hardcoded URLs",
                suggestion="Move URLs to environment variables or configuration"
            ))
        
        # Check for potential secrets
        secret_patterns = [
            r'password\s*=\s*["\'][^"\']+["\']',
            r'api_key\s*=\s*["\'][^"\']+["\']',
            r'secret\s*=\s*["\'][^"\']+["\']'
        ]
        
        for pattern in secret_patterns:
            matches = re.findall(pattern, code, re.IGNORECASE)
            if matches:
                issues.append(HallucinationIssue(
                    type="potential_secret",
                    severity="high",
                    entity="hardcoded_secrets",
                    message="Found potential hardcoded secrets",
                    suggestion="Use environment variables for sensitive data"
                ))
        
        return issues
    
    def _check_archon_patterns(self, code: str, file_path: str) -> List[HallucinationIssue]:
        """Check for Archon-specific patterns and conventions"""
        issues = []
        
        # Check if agent file follows Archon conventions
        if 'agents/' in file_path and 'BaseSpecializedAgent' not in code:
            issues.append(HallucinationIssue(
                type="archon_convention",
                severity="medium",
                entity="agent_inheritance",
                message="Agent classes should inherit from BaseSpecializedAgent",
                suggestion="Import and extend BaseSpecializedAgent for consistency"
            ))
        
        # Check MCP tool naming conventions
        if 'mcp/' in file_path and 'Tool(' in code:
            # Tool names should follow agent.action pattern
            tool_names = re.findall(r'name=["\']([\w.]+)["\']', code)
            for name in tool_names:
                if '.' not in name:
                    issues.append(HallucinationIssue(
                        type="mcp_naming",
                        severity="low",
                        entity=name,
                        message=f"MCP tool '{name}' should follow 'agent.action' pattern",
                        suggestion=f"Rename to follow pattern like 'product.{name}'"
                    ))
        
        # Check for proper async/await usage
        if 'async def' in code and 'await' not in code:
            issues.append(HallucinationIssue(
                type="async_usage",
                severity="medium",
                entity="async_function",
                message="Async function declared but no await statements found",
                suggestion="Add await statements or make function synchronous"
            ))
        
        return issues
    
    async def _validate_against_graph(self, 
                                     repo_graph_id: str,
                                     imports: Set[str],
                                     classes: Set[str], 
                                     functions: Set[str],
                                     method_calls: Set[str]) -> List[HallucinationIssue]:
        """Validate entities against knowledge graph"""
        
        issues = []
        
        try:
            # Query knowledge graph for validation
            response = await self.client.post(
                f"{self.kg_url}/kg/validate_entities",
                json={
                    "repo_graph_id": repo_graph_id,
                    "imports": list(imports),
                    "classes": list(classes),
                    "functions": list(functions),
                    "method_calls": list(method_calls)
                }
            )
            
            if response.status_code == 200:
                validation = response.json()
                
                # Check unknown classes
                unknown_classes = validation.get("unknown_classes", [])
                for cls in unknown_classes:
                    issues.append(HallucinationIssue(
                        type="unknown_class",
                        severity="high",
                        entity=cls,
                        message=f"Class '{cls}' not found in repository",
                        suggestion=f"Define class '{cls}' or import from correct module"
                    ))
                
                # Check unknown functions
                unknown_functions = validation.get("unknown_functions", [])
                for func in unknown_functions:
                    issues.append(HallucinationIssue(
                        type="unknown_function",
                        severity="medium",
                        entity=func,
                        message=f"Function '{func}' not found in repository",
                        suggestion=f"Implement function '{func}' or import from correct module"
                    ))
                
                # Check deprecated methods
                deprecated_methods = validation.get("deprecated_methods", [])
                for method in deprecated_methods:
                    issues.append(HallucinationIssue(
                        type="deprecated_method",
                        severity="medium",
                        entity=method,
                        message=f"Method '{method}' is deprecated",
                        suggestion=f"Use alternative method for '{method}'"
                    ))
        
        except Exception as e:
            # Graph validation failed, but this shouldn't block the check
            issues.append(HallucinationIssue(
                type="graph_query_failed",
                severity="low",
                entity="knowledge_graph",
                message=f"Graph validation failed: {str(e)}",
                suggestion="Continue without graph validation"
            ))
        
        return issues