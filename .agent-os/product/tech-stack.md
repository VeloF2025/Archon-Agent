# Tech Stack - Archon

## Architecture Overview

**Type**: Microservices-based AI agent platform  
**Deployment**: Docker containerization with 4 main services  
**Communication**: RESTful APIs with real-time Socket.IO updates  

## Core Services

### Frontend (Port 3737)
- **Framework**: React 18 with TypeScript
- **Build Tool**: Vite for fast development and building
- **Styling**: TailwindCSS for utility-first styling
- **State Management**: React Context and custom hooks
- **Real-time**: Socket.IO client for live updates
- **Testing**: Vitest with React Testing Library

### Main Server (Port 8181)
- **Framework**: FastAPI (Python 3.11+) for high-performance APIs
- **WebSockets**: Socket.IO for real-time agent communication
- **Background Tasks**: Async task processing
- **Middleware**: Custom logging and error handling
- **Validation**: Pydantic models for request/response validation

### MCP Server (Port 8051)
- **Protocol**: Model Context Protocol (MCP) over HTTP
- **Purpose**: Tool integration and external system connectivity
- **Tools**: Project management, RAG queries, code examples
- **Lightweight**: Minimal HTTP server for MCP operations

### Agents Service (Port 8052)
- **AI Framework**: PydanticAI for structured agent interactions
- **Agents**: 12 specialized agents with BaseAgent inheritance
- **Models**: OpenAI GPT-4o-mini (configurable per agent)
- **Quality**: Zero tolerance standards with comprehensive validation

## Database & Storage

### Primary Database
- **System**: Supabase (PostgreSQL + pgvector)
- **Vector Search**: pgvector extension for embeddings
- **Tables**: sources, documents, projects, tasks, code_examples
- **Real-time**: Supabase real-time subscriptions

### Caching & Performance
- **Vector Embeddings**: OpenAI text-embedding-3-small
- **Context Caching**: In-memory deduplication (Context Agent)
- **Background Processing**: Async crawling and embedding generation

## AI & ML Stack

### Language Models
- **Primary**: OpenAI GPT-4o-mini (cost-effective, high-performance)
- **Configurable**: Per-agent model selection via environment variables
- **Fallback**: Support for other OpenAI models

### Agent Framework
- **Core**: PydanticAI for structured agent behavior
- **Architecture**: BaseAgent[Dependencies, Result] inheritance pattern
- **Orchestration**: LangGraph for workflow coordination
- **Validation**: Comprehensive input/output validation

### Specialized Agents
```python
# Agent Configuration
AGENTS = {
    "document": DocumentAgent,      # Conversational document management
    "rag": RagAgent,               # Knowledge retrieval
    "context": ContextManagerAgent, # Context deduplication  
    "product": ProductAgent,        # Requirements & PM
    "builder": BuilderAgent,        # Code generation
    "security": SecurityAgent,      # OWASP scanning
    "testing": TestingAgent,        # Playwright E2E
    "ux": UXAgent,                 # WCAG compliance
    "architect": ArchitectAgent,    # Architecture decisions
    "workflow": WorkflowAgent,      # TDD enforcement
    "orchestrator": OrchestratorAgent, # Parallel coordination
    "automation": AutomationAgent   # Learning patterns
}
```

## Development Tools

### Package Management
- **Python**: `uv` for fast dependency management
- **Node.js**: npm with package-lock.json
- **Containers**: Docker Compose for service orchestration

### Code Quality
- **Python**: Ruff (linting), Black (formatting), Mypy (type checking)
- **TypeScript**: ESLint, Prettier, strict TypeScript configuration
- **Testing**: pytest (Python), Vitest (JavaScript/TypeScript)
- **Coverage**: >95% requirement with automated reporting

### Agent OS Integration
- **Workflow**: Spec-driven development (create-spec → create-tasks → execute-tasks)
- **Standards**: Zero tolerance quality with pre/post flight checks
- **Documentation**: Structured product mission and technical specifications
- **Context Management**: Deduplication and selective extraction patterns

## Infrastructure & Deployment

### Docker Configuration
```yaml
services:
  frontend:     # React UI on port 3737
  archon-server:  # Main API on port 8181
  archon-mcp:     # MCP tools on port 8051
  archon-agents:  # AI agents on port 8052
```

### Environment Variables
```bash
# Required
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_KEY=your-service-key

# Optional
OPENAI_API_KEY=your-openai-key
LOGFIRE_TOKEN=your-logfire-token
LOG_LEVEL=INFO
```

### Health Monitoring
- **Health Checks**: All containers report health status
- **Logging**: Structured logging with correlation IDs
- **Monitoring**: Optional Logfire integration for observability

## Security

### Authentication & Authorization
- **Supabase Auth**: Built-in user management and session handling
- **API Security**: Rate limiting and input validation
- **Environment**: Secure secret management with .env files

### Code Security
- **Security Agent**: OWASP vulnerability scanning
- **Input Validation**: Comprehensive Pydantic validation
- **Dependencies**: Regular security updates and vulnerability checks

## Performance Standards

### Response Times
- **Page Load**: <1.5 seconds
- **API Endpoints**: <200ms average
- **Agent Responses**: <5 seconds for complex tasks
- **Background Tasks**: Async processing for long operations

### Scalability
- **Horizontal**: Microservices can scale independently
- **Caching**: Context deduplication reduces API calls by 30-50%
- **Async**: Non-blocking operations for high concurrency

## Development Workflow

### Agent OS Integration
1. **analyze-product.md** - Analyze existing codebase
2. **create-spec.md** - Generate technical specifications
3. **create-tasks.md** - Break down into actionable tasks
4. **execute-tasks.md** - Parallel agent execution
5. **complete-tasks.md** - Validation and completion

### Quality Standards
- **Zero Tolerance**: No errors, warnings, or technical debt
- **TDD**: Tests written before implementation
- **Documentation**: Comprehensive and up-to-date
- **Security**: OWASP compliance required
- **Accessibility**: WCAG standards enforced