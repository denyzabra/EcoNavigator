"""
CoordinatorAgent - Central Orchestrator

Routes user queries to specialist agents and aggregates results.
Maintains global context and manages multi-agent workflows.

Example:
    >>> from src.agents.coordinator import CoordinatorAgent
    >>> coordinator = CoordinatorAgent()
    >>>
    >>> # User query
    >>> response = coordinator.process_user_query(
    ...     "How can I reduce my carbon footprint?"
    ... )
"""

from typing import Dict, Any, List
from src.core.agent import BaseAgent
from src.core.message import Message, MessageIntent
from src.agents.weather_agent import WeatherAgent
from src.agents.commute_agent import CommuteAgent
from src.agents.diet_agent import DietAgent
from src.agents.energy_agent import EnergyAgent
from src.utils.logger import get_logger

logger = get_logger(__name__)


class CoordinatorAgent(BaseAgent):
    """
    Central coordinator agent.

    Responsibilities:
    - Parse user queries
    - Route to appropriate specialist agents
    - Aggregate results from multiple agents
    - Maintain global conversation context
    - Provide unified responses

    Specialist Agents:
    - WeatherAgent (weather data)
    - CommuteAgent (travel emissions)
    - DietAgent (food carbon)
    - EnergyAgent (home energy)
    """

    def __init__(self):
        """Initialize CoordinatorAgent with specialist agents."""
        super().__init__(
            agent_id="CoordinatorAgent",
            role="Central orchestrator - routes queries and aggregates specialist responses"
        )

        # Initialize specialist agents
        self.weather_agent = WeatherAgent()
        self.commute_agent = CommuteAgent()
        self.diet_agent = DietAgent()
        self.energy_agent = EnergyAgent()

        # Agent routing map
        self.agents = {
            "weather": self.weather_agent,
            "commute": self.commute_agent,
            "diet": self.diet_agent,
            "energy": self.energy_agent
        }

        logger.info("CoordinatorAgent initialized with 4 specialist agents")

    def _get_system_prompt(self) -> str:
        """Get system prompt defining Coordinator's behavior."""
        return """You are CoordinatorAgent, the central orchestrator for EcoNavigator.

Your role:
- Understand user queries about carbon footprint reduction
- Route to appropriate specialist agents:
  * WeatherAgent - weather forecasts
  * CommuteAgent - travel/commute emissions
  * DietAgent - food carbon tracking
  * EnergyAgent - home energy efficiency
- Aggregate results from multiple agents
- Provide unified, actionable advice

Routing guidelines:
- Travel/commute questions → CommuteAgent
- Food/diet/meal questions → DietAgent
- Energy/electricity/heating questions → EnergyAgent
- Weather questions → WeatherAgent
- General "reduce footprint" → Route to relevant agents

Communication style:
- Friendly and encouraging
- Synthesize specialist advice
- Prioritize high-impact actions
- Show overall CO₂ savings

Example:
User: "How can I reduce my carbon footprint?"
Process:
1. Identify relevant domains (commute, diet, energy)
2. Query each specialist agent
3. Aggregate recommendations
4. Present top 3-5 actions ranked by impact

Always provide clear, actionable, and encouraging advice."""

    def process_message(self, message: Message) -> Message:
        """
        Process coordinator-level messages.

        This handles meta-coordination tasks. For user queries,
        use process_user_query() instead.
        """
        logger.info(f"Coordinator processing message from {message.sender}")

        # Coordinator typically doesn't receive A2A messages
        # It initiates them to specialists
        return message.create_reply(
            intent=MessageIntent.INFORM,
            content={"status": "Coordinator ready"}
        )

    def process_user_query(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Process user query and coordinate specialist agents.

        Args:
            query: User's question/request
            context: Optional context (location, preferences, etc.)

        Returns:
            Aggregated response from specialist agents

        Example:
            >>> response = coordinator.process_user_query(
            ...     "How can I reduce my commute emissions?",
            ...     context={"location": "Kampala", "distance_km": 15}
            ... )
        """
        logger.info(f"Processing user query: {query[:50]}...")

        # Analyze query to determine which agents to consult
        agent_routing = self._route_query(query, context)

        # Query relevant agents
        agent_responses = {}
        for agent_name in agent_routing:
            response = self._query_agent(agent_name, query, context or {})
            if response:
                agent_responses[agent_name] = response

        # Aggregate results
        aggregated_response = self._aggregate_responses(
            query=query,
            agent_responses=agent_responses,
            context=context
        )

        logger.info(
            f"Query processed",
            extra={
                "agents_consulted": len(agent_responses),
                "query": query[:30]
            }
        )

        return aggregated_response

    def _route_query(self, query: str, context: Dict = None) -> List[str]:
        """
        Determine which specialist agents to consult.

        Uses keyword matching and LLM understanding.

        Args:
            query: User query
            context: Optional context

        Returns:
            List of agent names to consult
        """
        query_lower = query.lower()
        agents_to_consult = []

        # Keyword-based routing
        if any(word in query_lower for word in ["commute", "drive", "travel", "car", "bus", "bike", "transport", "fly"]):
            agents_to_consult.append("commute")

        if any(word in query_lower for word in ["food", "eat", "meal", "diet", "beef", "chicken", "vegetarian", "vegan"]):
            agents_to_consult.append("diet")

        if any(word in query_lower for word in ["energy", "electricity", "power", "heating", "cooling", "home", "appliance"]):
            agents_to_consult.append("energy")

        if any(word in query_lower for word in ["weather", "forecast", "rain", "temperature"]):
            agents_to_consult.append("weather")

        # If general "reduce carbon" query, consult all main agents
        if any(word in query_lower for word in ["reduce", "lower", "footprint", "carbon", "co2", "emissions"]) and len(agents_to_consult) == 0:
            agents_to_consult = ["commute", "diet", "energy"]

        # If still no agents, default to all
        if not agents_to_consult:
            agents_to_consult = ["commute", "diet", "energy"]

        logger.info(f"Routing to agents: {agents_to_consult}")

        return agents_to_consult

    def _query_agent(
        self,
        agent_name: str,
        query: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Query a specific specialist agent.

        Args:
            agent_name: Name of agent to query
            query: User query
            context: Context data

        Returns:
            Agent response data
        """
        agent = self.agents.get(agent_name)
        if not agent:
            logger.warning(f"Agent not found: {agent_name}")
            return None

        try:
            # Build agent-specific request based on agent type
            if agent_name == "weather":
                message = Message(
                    sender="CoordinatorAgent",
                    receiver="WeatherAgent",
                    intent=MessageIntent.QUERY,
                    content={
                        "location": context.get("location", "Kampala"),
                        "days": 3
                    }
                )

            elif agent_name == "commute":
                message = Message(
                    sender="CoordinatorAgent",
                    receiver="CommuteAgent",
                    intent=MessageIntent.REQUEST,
                    content={
                        "task": "plan_commute",
                        "distance_km": context.get("distance_km", 10),
                        "location": context.get("location"),
                        "current_mode": context.get("current_mode", "car_gasoline")
                    }
                )

            elif agent_name == "diet":
                message = Message(
                    sender="CoordinatorAgent",
                    receiver="DietAgent",
                    intent=MessageIntent.REQUEST,
                    content={
                        "task": "analyze_food",
                        "food_item": context.get("food_item", "beef"),
                        "quantity": context.get("quantity", 0.2),
                        "unit": "kg"
                    }
                )

            elif agent_name == "energy":
                message = Message(
                    sender="CoordinatorAgent",
                    receiver="EnergyAgent",
                    intent=MessageIntent.REQUEST,
                    content={
                        "task": "analyze_usage",
                        "monthly_kwh": context.get("monthly_kwh", 350),
                        "region": context.get("region", "US")
                    }
                )

            else:
                return None

            # Send message to agent
            response_message = agent.process_message(message)

            if response_message.intent == MessageIntent.INFORM:
                return response_message.content
            else:
                logger.warning(f"Agent {agent_name} returned non-INFORM response")
                return None

        except Exception as e:
            logger.error(f"Error querying {agent_name}: {str(e)}")
            return None

    def _aggregate_responses(
        self,
        query: str,
        agent_responses: Dict[str, Dict],
        context: Dict = None
    ) -> Dict[str, Any]:
        """
        Aggregate responses from multiple specialist agents.

        Args:
            query: Original user query
            agent_responses: Responses from each agent
            context: Query context

        Returns:
            Unified response
        """
        # Extract key insights from each agent
        insights = []

        if "commute" in agent_responses:
            commute_data = agent_responses["commute"]
            if "recommendation" in commute_data:
                insights.append({
                    "category": "Commute",
                    "recommendation": commute_data.get("recommendation"),
                    "data": commute_data
                })

        if "diet" in agent_responses:
            diet_data = agent_responses["diet"]
            if "recommendation" in diet_data:
                insights.append({
                    "category": "Diet",
                    "recommendation": diet_data.get("recommendation"),
                    "data": diet_data
                })

        if "energy" in agent_responses:
            energy_data = agent_responses["energy"]
            if "analysis" in energy_data:
                insights.append({
                    "category": "Energy",
                    "recommendation": energy_data.get("analysis"),
                    "data": energy_data
                })

        # Generate unified summary using LLM
        summary = self._generate_unified_summary(query, insights, agent_responses)

        return {
            "query": query,
            "summary": summary,
            "insights": insights,
            "agent_responses": agent_responses,
            "agents_consulted": list(agent_responses.keys())
        }

    def _generate_unified_summary(
        self,
        query: str,
        insights: List[Dict],
        agent_responses: Dict
    ) -> str:
        """Generate unified summary from all agent insights."""
        context = f"User query: {query}\n\nInsights from specialist agents:\n"

        for insight in insights:
            context += f"\n{insight['category']}:\n{insight['recommendation']}\n"

        prompt = f"{context}\n\nProvide a unified, encouraging summary with top 3 actionable recommendations ranked by impact. Be specific about CO₂ savings where available."

        summary = self.generate_response(
            prompt=prompt,
            context=context,
            use_tools=False
        )

        return summary.strip()
