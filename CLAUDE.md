# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Context

EcoNavigator is a **multi-agent AI system** for carbon footprint reduction, built as a Kaggle 5-Day Generative AI course capstone. It demonstrates multi-agent orchestration, RAG (Retrieval-Augmented Generation), and domain-specific LLM applications using **Google Gemini API**.

**Current Status**: Phase 2 complete (core infrastructure built). Phase 3+ in progress (agents, RAG, tools).

## Core Architecture

### Multi-Agent System Design

This is a **hybrid multi-agent architecture** where:

1. **CoordinatorAgent** routes user queries to specialist agents and aggregates results
2. **Specialist Agents** (CommuteAgent, DietAgent, EnergyAgent, WeatherAgent) handle domain-specific tasks
3. Agents communicate via **A2A (Agent-to-Agent) protocol** using structured JSON messages
4. Tools are accessed via **MCP (Model Context Protocol)** interface

**Key insight**: Each agent inherits from `BaseAgent` (in [src/core/agent.py](src/core/agent.py)), which provides:
- Gemini LLM integration
- Message handling (A2A protocol)
- Tool calling capabilities (MCP)
- Context/memory management

### Agent Communication Flow

```
User Query
  ↓
CoordinatorAgent (orchestrator)
  ├─→ Message(intent=REQUEST) → CommuteAgent
  │     └─→ calls CO2Calculator tool
  │     └─→ Message(intent=INFORM) with results
  ├─→ Message(intent=REQUEST) → DietAgent
  └─→ Message(intent=QUERY) → WeatherAgent
  ↓
CoordinatorAgent aggregates responses
  ↓
Returns to User
```

### Message Protocol (A2A)

All inter-agent communication uses `Message` class ([src/core/message.py](src/core/message.py:46-81)):

```python
Message(
    sender="Coordinator",
    receiver="CommuteAgent",
    intent=MessageIntent.REQUEST,  # REQUEST, INFORM, PROPOSE, CONFIRM, REJECT, QUERY
    content={...},                 # Task-specific payload
    thread_id="uuid"              # Links multi-turn conversations
)
```

**Critical**: Use `message.create_reply()` to maintain conversation threads - it automatically swaps sender/receiver and links thread_id.

### Tool System (MCP)

Tools inherit from `BaseTool` ([src/core/tool.py](src/core/tool.py:65-127)) and return `ToolResult`:

```python
class CO2Calculator(BaseTool):
    name = "calculate_co2"

    def execute(self, activity: str, distance_km: float) -> ToolResult:
        # Returns: ToolResult(success=True, data={...})
        # or: ToolResult(success=False, error="...")
```

Tools are registered per-agent via `agent.register_tool(tool)` and invoked with `agent.call_tool(name, **kwargs)`.

## Development Commands

### Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Verify Gemini API key is set
grep GEMINI_API_KEY .env
```

### Running (when UI implemented - Phase 7)
```bash
# CLI interface
python app/cli.py

# Web interface
streamlit run app/web.py
```

### Testing (when tests added - Phase 8)
```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_agents.py

# Run with coverage
pytest --cov=src tests/
```

## Key Implementation Patterns

### Creating a New Agent

**Pattern**: Inherit from `BaseAgent`, implement `_get_system_prompt()` and `process_message()`:

```python
from src.core.agent import BaseAgent
from src.core.message import Message, MessageIntent

class MyAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_id="MyAgent",
            role="Brief role description"
        )
        self.register_tool(MyTool())  # Register tools

    def _get_system_prompt(self) -> str:
        return """You are MyAgent, specialized in X.
        Your capabilities: ...
        Always prioritize: ..."""

    def process_message(self, message: Message) -> Message:
        if message.intent == MessageIntent.REQUEST:
            task = message.content.get("task")
            result = self._handle_task(task, message.content)
            return message.create_reply(
                intent=MessageIntent.INFORM,
                content=result
            )
```

**Important**:
- System prompts define agent behavior - be specific about role, capabilities, priorities
- Always use `message.create_reply()` to maintain conversation context
- Use RAG retrieval in `process_message()` to ground responses (after Phase 3)

### Creating a New Tool

**Pattern**: Inherit from `BaseTool`, implement `execute()`:

```python
from src.core.tool import BaseTool, ToolResult

class MyTool(BaseTool):
    name = "my_tool_name"
    description = "What this tool does"

    def execute(self, **kwargs) -> ToolResult:
        try:
            result = perform_action(kwargs)
            return ToolResult(success=True, data=result)
        except Exception as e:
            return ToolResult(success=False, error=str(e))

    def get_schema(self) -> Dict:
        # Define parameters for LLM function calling
        return {
            "name": self.name,
            "description": self.description,
            "parameters": {...}
        }
```

**Important**: Tools must handle errors gracefully and return `ToolResult` with `success=False` rather than raising exceptions.

### Using RAG (After Phase 3)

**Pattern**: Retrieve domain knowledge before generating responses:

```python
from src.rag.retrieval import retrieve_knowledge

# In agent's process_message():
context = retrieve_knowledge(
    query="car emissions",
    collection="emission_factors",
    top_k=3
)

response = self.generate_response(
    prompt=user_query,
    context=context  # Grounds LLM in factual data
)
```

**Critical**: RAG prevents hallucinations by grounding responses in `config/emission_factors.json` data.

## Domain Data

### Emission Factors Database

**Location**: [config/emission_factors.json](config/emission_factors.json)

Contains CO₂ emission factors for:
- **Transport**: car (gasoline/diesel/electric), bus, train, bike, walking, flights
- **Energy**: electricity (by grid mix), natural gas, heating oil
- **Food**: beef, chicken, vegetables, plant-based alternatives
- **Regional grids**: Country-specific electricity emission factors

**Usage**: Agents retrieve from this via RAG (Phase 3+) or direct lookup to calculate emissions.

**Example**:
```json
{
  "transport": {
    "car_gasoline": {"co2_kg_per_km": 0.192},
    "bus": {"co2_kg_per_km": 0.089}
  }
}
```

## Configuration

### Settings ([config/settings.py](config/settings.py))

Central configuration loads from `.env`:
- `GEMINI_API_KEY` - Required for all LLM operations
- `GEMINI_MODEL_NAME` - Default: `"gemini-1.5-flash"` (cost-effective for multi-agent)
- `CHROMA_PERSIST_DIRECTORY` - ChromaDB vector store location
- `SESSION_MEMORY_MAX_MESSAGES` - Context window management (default: 20)

**Important**: Use `gemini-1.5-flash` not `gemini-pro` to minimize costs in multi-agent scenarios.

## Development Workflow (Phased Implementation)

**Phase 2 (COMPLETE)**: Core infrastructure (BaseAgent, Message, Tool, utilities)
**Phase 3 (NEXT)**: ChromaDB + RAG + embeddings
**Phase 4**: Tools (CO2Calculator, WeatherTool, NutritionTool)
**Phase 5**: Specialist agents (Commute, Diet, Energy, Weather, Coordinator)
**Phase 6**: Memory management (session + long-term with vector retrieval)
**Phase 7**: User interfaces (CLI, Streamlit web app)
**Phase 8**: Testing, observability, Docker deployment

See [PHASES_PLAN.md](PHASES_PLAN.md) for detailed roadmap.

## Agent Responsibilities

When implementing agents (Phase 5):

- **CoordinatorAgent**: Parse queries, route to specialists, aggregate results. Does NOT call domain tools directly.
- **CommuteAgent**: Travel emissions calculation, route optimization. Tools: CO2Calculator.
- **DietAgent**: Food carbon tracking, plant-based suggestions. Tools: NutritionTool.
- **EnergyAgent**: Home energy analysis (simulated - user input based, no hardware). Tools: CO2Calculator.
- **WeatherAgent**: Weather data fetching. Tools: WeatherTool (OpenWeatherMap API).

## Common Utilities

### Logging ([src/utils/logger.py](src/utils/logger.py))

Use structured logging for observability:
```python
from src.utils.logger import get_logger

logger = get_logger(__name__)
logger.info("Agent started", extra={"agent_id": "CommuteAgent", "task": "plan_route"})
```

Logs to both console and `logs/econavigator.log`.

### Helpers ([src/utils/helpers.py](src/utils/helpers.py))

Common functions:
- `format_co2(kg)` - Human-readable CO₂ formatting (handles kg/g/tonnes)
- `calculate_distance(coord1, coord2)` - Haversine distance between coordinates
- `parse_coordinates(str)` - Parse lat/lon strings

## Design Decisions Reference

**Gemini Flash vs Pro**: Flash chosen for cost/speed in multi-agent system (sufficient for routing/summarization)
**ChromaDB vs cloud**: Local ChromaDB for development, can migrate to Vertex AI for production
**No Fine-Tuning**: RAG sufficient for domain knowledge (emission factors), more flexible than fine-tuning
**EnergyAgent No Hardware**: Simulated via user input - educational tool, not production IoT

## File Organization

```
src/core/          - Base classes (Agent, Message, Tool) - READ THESE FIRST
src/agents/        - Specialist agent implementations
src/tools/         - MCP tools (CO2 calculator, APIs)
src/rag/           - RAG system (embeddings, retrieval)
src/memory/        - Memory management (session, long-term)
src/utils/         - Logging, helpers
config/            - Settings, emission factors database
data/              - ChromaDB storage, knowledge base, user profiles
app/               - CLI and web interfaces
```

## When Adding New Features

1. **New Agent**: Follow BaseAgent pattern, define clear system prompt, register needed tools
2. **New Tool**: Follow BaseTool pattern, return ToolResult, handle errors gracefully
3. **New Emission Data**: Add to `config/emission_factors.json`, will be auto-indexed by RAG
4. **Logging**: Use structured logging with agent_id and task context
5. **Messages**: Always use MessageIntent enum, maintain thread_id for multi-turn

## API Keys

Required: `GEMINI_API_KEY` (configured in `.env`)
Optional: `OPENWEATHER_API_KEY`, `CARBON_INTERFACE_API_KEY`, `EDAMAM_APP_ID/KEY`

Missing optional keys will cause specific tool failures but won't break core system.
