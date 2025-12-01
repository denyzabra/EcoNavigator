# 🌍 EcoNavigator - Multi-Agent Carbon Footprint Assistant

**A sophisticated AI-powered carbon footprint tracking and reduction assistant built with Google Gemini 2.5**

EcoNavigator is an intelligent system that helps users understand and reduce their carbon footprint through personalized recommendations. It employs multiple specialized AI agents that collaborate to provide comprehensive environmental insights.

**Kaggle 5-Day Generative AI Intensive Course - Capstone Project**

---

## 🎯 Project Overview

This capstone project demonstrates mastery of key Generative AI concepts:

- ✅ **Foundation LLMs & Text Generation** - Gemini 2.5 Flash for natural language understanding
- ✅ **Prompt Engineering** - Role-specific system prompts and few-shot examples
- ✅ **Embeddings & Vector Stores** - ChromaDB with Gemini Embedding-001
- ✅ **Multi-Agent Systems** - 5 specialized agents with A2A communication protocol
- ✅ **RAG (Retrieval-Augmented Generation)** - Grounding responses in EPA/IPCC emission data
- ✅ **Memory Management** - Session and long-term memory with semantic retrieval
- ✅ **Tool Calling (MCP)** - Standardized tool integration protocol

---

## 🏗️ Architecture

### Multi-Agent System

```
User Query
    ↓
CoordinatorAgent (orchestrator)
    ↓
├── CommuteAgent (transportation emissions)
├── DietAgent (food carbon footprint)
├── EnergyAgent (home energy efficiency)
└── WeatherAgent (weather context for recommendations)
```

### Agent-to-Agent (A2A) Communication

Custom message protocol with structured intents:
```json
{
  "sender": "CoordinatorAgent",
  "receiver": "CommuteAgent",
  "intent": "REQUEST",
  "content": {
    "query": "Calculate emissions for 10km car trip"
  },
  "message_id": "uuid",
  "thread_id": "uuid"
}
```

**Message Intents**: REQUEST, INFORM, PROPOSE, CONFIRM, REJECT, QUERY

### RAG Pipeline

```
User Query → Semantic Search (ChromaDB) → Relevant Emission Factors → Gemini 2.5 → Grounded Response
```

### Memory System

- **Session Memory**: Short-term conversation history (sliding window, max 20 messages)
- **Long-Term Memory**: Vector-based user preference storage with semantic retrieval

---

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.13+
- Gemini API key ([Get one here](https://aistudio.google.com/app/apikey))
- Optional: OpenWeatherMap API key for weather features

### 2. Installation

```bash
# Clone repository
git clone <your-repo-url>
cd EcoNavigator

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

Create a `.env` file in the project root:

```env
# Required
GEMINI_API_KEY=your_gemini_api_key_here

# Optional (for weather features)
OPENWEATHER_API_KEY=your_openweather_api_key_here

# Optional (future integrations)
CARBON_INTERFACE_API_KEY=
EDAMAM_APP_ID=
EDAMAM_APP_KEY=
```

### 4. Run the Application

**Web Application (Recommended):**
```bash
streamlit run app.py
```
Open [http://localhost:8501](http://localhost:8501) in your browser

**Command-Line Interface:**
```bash
python -m src.ui.cli
```

**Test Multi-Agent System:**
```bash
python test_agents.py
```

---

## 📁 Project Structure

```
EcoNavigator/
├── app.py                          # Streamlit web application
├── test_agents.py                  # Test script for multi-agent system
├── requirements.txt                # Python dependencies
├── .env                            # Environment variables (API keys)
│
├── config/
│   ├── settings.py                 # Central configuration
│   └── emission_factors.json      # EPA/IPCC emission data
│
├── src/
│   ├── core/                       # Core infrastructure
│   │   ├── agent.py                # Base agent class
│   │   ├── message.py              # A2A messaging protocol
│   │   ├── tool.py                 # MCP tool interface
│   │   └── vector_store.py         # ChromaDB wrapper
│   │
│   ├── agents/                     # Specialist agents
│   │   ├── coordinator.py          # Main orchestrator
│   │   ├── commute_agent.py        # Transportation expert
│   │   ├── diet_agent.py           # Food carbon expert
│   │   ├── energy_agent.py         # Energy efficiency expert
│   │   └── weather_agent.py        # Weather data provider
│   │
│   ├── tools/                      # MCP tools
│   │   ├── co2_calculator.py       # Emission calculations
│   │   ├── nutrition_api.py        # Food carbon lookup
│   │   └── weather_api.py          # Weather integration
│   │
│   ├── memory/                     # Memory management
│   │   ├── session_memory.py       # Short-term context
│   │   └── long_term_memory.py     # Persistent preferences
│   │
│   ├── rag/                        # RAG system
│   │   ├── embeddings.py           # Gemini embeddings
│   │   ├── retrieval.py            # Semantic search
│   │   └── indexing.py             # Vector indexing
│   │
│   ├── ui/                         # User interfaces
│   │   └── cli.py                  # Command-line interface
│   │
│   └── utils/
│       └── logger.py               # Logging utilities
│
└── data/
    └── chroma_db/                  # Vector store persistence
```

---

## ✨ Features

### 🤖 Streamlit Web Application

**Chat Tab:**
- Conversational AI assistant with multi-agent routing
- Natural language understanding
- Context-aware responses with memory

**Calculators Tab:**
- **Commute Calculator**: Compare emissions across transport modes
- **Food Calculator**: Analyze meal carbon footprint with plant-based alternatives
- **Energy Calculator**: Estimate home energy emissions by region

**Analytics Tab:**
- Real-time CO2 savings tracker
- Interactive Plotly charts comparing to benchmarks
- Tree equivalent calculator
- Progress visualization

### 💬 Command-Line Interface

```bash
# Available commands
/clear  - Clear conversation history
/stats  - Show session statistics
/memory - View stored user preferences
/quit   - Exit EcoNavigator
```

---

## 📊 Example Queries

### Simple Queries (Single Agent)

**Commute:**
```
"What's the carbon footprint of driving 15km to work?"
→ Routes to CommuteAgent
```

**Diet:**
```
"What's the carbon footprint of eating 200g of beef?"
→ Routes to DietAgent
```

**Energy:**
```
"How can I reduce my home energy consumption?"
→ Routes to EnergyAgent
```

### Complex Queries (Multi-Agent)

```
"I drive 20km daily and eat beef 3 times a week. How can I reduce my carbon footprint?"
→ Routes to CommuteAgent + DietAgent
→ Coordinator aggregates responses with personalized recommendations
```

---

## 🔧 Key Technologies

| Category | Technology |
|----------|------------|
| **LLM** | Google Gemini 2.5 Flash |
| **Embeddings** | Gemini Embedding-001 |
| **Vector Store** | ChromaDB |
| **Web Framework** | Streamlit |
| **Visualization** | Plotly |
| **Data Validation** | Pydantic |
| **APIs** | OpenWeatherMap |
| **Data Sources** | EPA, IPCC emission factors |

---

## 🧠 Technical Highlights

### 1. Agent Coordination

```python
# Coordinator routes query to relevant agents
agent_routing = self._route_query(query)  # ["CommuteAgent", "DietAgent"]

# Agents consulted in sequence
agent_responses = {}
for agent_name in agent_routing:
    response = self._query_agent(agent_name, query, context)
    agent_responses[agent_name] = response

# Aggregated response with insights
summary = self._aggregate_responses(query, agent_responses, context)
```

### 2. RAG Pipeline

```python
# Semantic search in knowledge base
relevant_docs = retrieve_knowledge(
    query="car emissions factors",
    top_k=5
)

# LLM grounds response in retrieved facts
response = gemini.generate(
    system_prompt=agent_prompt,
    context=relevant_docs,
    query=user_query
)
```

### 3. Memory System

```python
# Store user preference in vector DB
long_term_memory.store_fact(
    fact="User drives gasoline car 20km daily",
    category="commute"
)

# Retrieve relevant context for personalization
user_context = long_term_memory.retrieve_facts(
    query="commute preferences",
    top_k=5
)
```

### 4. Tool Calling (MCP)

```python
# Standardized tool interface
result = co2_calculator.execute(
    activity="driving",
    distance_km=15.0,
    vehicle_type="car_gasoline"
)

# Returns ToolResult with success/error handling
if result.success:
    emissions = result.data['co2_kg']
    alternatives = result.data['alternatives']
```

---

## 📈 Performance

- **Response Time**: < 2 seconds for simple queries
- **Multi-Agent Coordination**: Efficient sequential processing
- **Memory Retrieval**: Top-k=5 semantic search
- **Embedding Generation**: Cached for repeated queries

---

## 🌟 Project Highlights

### Course Concepts Demonstrated

1. **Foundation LLMs** - Gemini 2.5 for natural language generation
2. **Prompt Engineering** - Agent-specific system prompts with examples
3. **Embeddings** - Semantic vector representations for RAG
4. **Vector Stores** - ChromaDB for persistent knowledge base
5. **Multi-Agent Systems** - Collaborative AI with specialized roles
6. **Tool Use** - MCP protocol for calculator integrations
7. **Memory** - Context management across conversations
8. **Real-World Application** - Practical carbon footprint tracking

### Innovation

- **Hybrid Orchestration**: Central coordinator with specialist agents
- **Context-Aware Recommendations**: Weather + user preferences + emission data
- **Educational UX**: Visual analytics showing impact vs. benchmarks
- **Extensible Architecture**: Easy to add new agents or tools

---

## 🚧 Future Enhancements

- [ ] CarbonInterface API integration for real-time calculations
- [ ] Edamam API for comprehensive nutrition data
- [ ] Time-series tracking of carbon journey
- [ ] Social features for community challenges
- [ ] ML-based personalized recommendation engine
- [ ] Mobile app with offline support
- [ ] Multi-language support
- [ ] Docker deployment with Cloud Run

---

## 📝 License

MIT License - Built for educational purposes (Kaggle Capstone Project, December 2025)

---

## 🙏 Acknowledgments

- **Kaggle**: 5-Day Generative AI Intensive Course
- **Google**: Gemini 2.5 API and comprehensive documentation
- **EPA/IPCC**: Authoritative emission factor data sources
- **OpenWeatherMap**: Real-time weather data integration

---

## 📧 Contact

Built as a capstone project for the Kaggle 5-Day Generative AI Intensive Course

**Technologies**: Python • Gemini 2.5 • ChromaDB • Streamlit • Plotly • RAG • Multi-Agent AI

---

**Built with care for a sustainable future 🌱**
