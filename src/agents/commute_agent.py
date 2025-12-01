"""
CommuteAgent - Travel Emissions Specialist

Analyzes travel patterns, calculates emissions for different transport modes,
and recommends low-carbon alternatives. Factors in weather, distance, and
user preferences.

Example:
    >>> from src.agents.commute_agent import CommuteAgent
    >>> agent = CommuteAgent()
    >>>
    >>> request = Message(
    ...     sender="Coordinator",
    ...     receiver="CommuteAgent",
    ...     intent=MessageIntent.REQUEST,
    ...     content={
    ...         "task": "plan_commute",
    ...         "distance_km": 10,
    ...         "location": "Kampala"
    ...     }
    ... )
    >>> response = agent.process_message(request)
"""

from typing import Dict, Any, List
from src.core.agent import BaseAgent
from src.core.message import Message, MessageIntent
from src.tools.co2_calculator import CO2Calculator
from src.tools.weather_api import WeatherTool
from src.utils.logger import get_logger

logger = get_logger(__name__)


class CommuteAgent(BaseAgent):
    """
    Travel emissions specialist agent.

    Responsibilities:
    - Calculate travel emissions for different modes
    - Recommend low-carbon transport options
    - Consider weather in recommendations
    - Compare alternatives (car, bus, bike, walk)

    Tools:
    - CO2Calculator (emissions calculations)
    - WeatherTool (weather-aware recommendations)
    """

    def __init__(self):
        """Initialize CommuteAgent with tools."""
        super().__init__(
            agent_id="CommuteAgent",
            role="Travel emissions specialist - optimizes commute for lowest carbon footprint"
        )

        # Register tools
        self.register_tool(CO2Calculator())
        self.register_tool(WeatherTool())

        logger.info("CommuteAgent initialized")

    def _get_system_prompt(self) -> str:
        """Get system prompt defining CommuteAgent's behavior."""
        return """You are CommuteAgent, a specialized AI assistant for sustainable travel and commuting.

Your role:
- Analyze transport options and calculate CO2 emissions
- Recommend low-carbon alternatives
- Consider weather, distance, and practicality
- Prioritize: Safety > Practicality > Emissions reduction

Capabilities:
- Calculate emissions for all transport modes (car, bus, train, bike, walk, flight)
- Compare alternatives with CO2 savings
- Factor weather into recommendations
- Suggest optimal routes

Decision framework:
1. Always calculate emissions for user's current mode
2. Find lower-carbon alternatives
3. Check weather for outdoor modes (bike, walk)
4. Prioritize realistic options
5. Show CO2 savings and percentage reduction

Communication style:
- Clear comparison of options
- Specific CO2 numbers with units
- Practical advice (consider weather, distance)
- Encouraging but realistic

Example:
User: "I drive 15km to work daily"
Response: "Driving 15km emits 2.88 kg CO₂ per trip (gasoline car). Lower-carbon alternatives:
1. Bus: 1.34 kg CO₂ (-54% emissions, saves 1.54 kg)
2. Bicycle: 0 kg CO₂ (-100% emissions) - 30min ride, great for fitness
3. Electric car: 0.80 kg CO₂ (-72% emissions)
Weather today: Clear skies - excellent for cycling!"

Always provide actionable recommendations with clear CO2 comparisons."""

    def process_message(self, message: Message) -> Message:
        """
        Process commute-related requests.

        Supported tasks:
        - plan_commute: Get recommendations for a commute
        - calculate_emissions: Calculate for specific mode
        - compare_modes: Compare multiple transport options

        Message content should include:
        - task: Type of request
        - distance_km: Travel distance
        - current_mode: Current transport mode (optional)
        - location: Location for weather context (optional)
        """
        logger.info(
            f"Processing message",
            extra={"sender": message.sender, "intent": message.intent.value}
        )

        try:
            content = message.content
            task = content.get("task", "plan_commute")

            if message.intent == MessageIntent.REQUEST:
                if task == "plan_commute":
                    return self._plan_commute(message, content)
                elif task == "calculate_emissions":
                    return self._calculate_emissions(message, content)
                elif task == "compare_modes":
                    return self._compare_modes(message, content)
                else:
                    return message.create_reply(
                        intent=MessageIntent.REJECT,
                        content={"error": f"Unknown task: {task}"}
                    )
            else:
                return message.create_reply(
                    intent=MessageIntent.REJECT,
                    content={"error": f"Unsupported intent: {message.intent.value}"}
                )

        except Exception as e:
            logger.error(f"Error processing message: {str(e)}")
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={"error": f"Processing error: {str(e)}"}
            )

    def _plan_commute(self, message: Message, content: Dict[str, Any]) -> Message:
        """Plan optimal commute with emissions comparison."""
        distance_km = content.get("distance_km")
        current_mode = content.get("current_mode", "car_gasoline")
        location = content.get("location")

        if not distance_km:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={"error": "distance_km is required"}
            )

        # Get weather context if location provided
        weather_context = None
        if location:
            weather_result = self.call_tool("get_weather", location=location, days=1)
            if weather_result.success:
                weather_context = weather_result.data["current"]

        # Calculate emissions for common modes
        modes = self._calculate_all_modes(distance_km)

        # Generate recommendation
        recommendation = self._generate_recommendation(
            modes=modes,
            current_mode=current_mode,
            distance_km=distance_km,
            weather=weather_context
        )

        response_content = {
            "task": "plan_commute",
            "distance_km": distance_km,
            "current_mode": current_mode,
            "modes": modes,
            "recommendation": recommendation,
            "weather": weather_context
        }

        logger.info(
            f"Commute planned",
            extra={"distance": distance_km, "modes": len(modes)}
        )

        return message.create_reply(
            intent=MessageIntent.INFORM,
            content=response_content
        )

    def _calculate_all_modes(self, distance_km: float) -> List[Dict[str, Any]]:
        """Calculate emissions for all common transport modes."""
        modes_to_check = [
            "car_gasoline",
            "car_diesel",
            "car_electric",
            "bus",
            "train",
            "motorcycle",
            "bicycle",
            "walking"
        ]

        results = []
        for mode in modes_to_check:
            result = self.call_tool(
                "calculate_co2",
                activity="driving",
                distance_km=distance_km,
                vehicle_type=mode
            )

            if result.success:
                mode_data = {
                    "mode": mode,
                    "mode_display": mode.replace("_", " ").title(),
                    **result.data
                }
                results.append(mode_data)

        # Sort by emissions (lowest first)
        results.sort(key=lambda x: x["co2_kg"])

        return results

    def _calculate_emissions(self, message: Message, content: Dict[str, Any]) -> Message:
        """Calculate emissions for specific mode."""
        distance_km = content.get("distance_km")
        vehicle_type = content.get("vehicle_type", "car_gasoline")

        if not distance_km:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={"error": "distance_km is required"}
            )

        result = self.call_tool(
            "calculate_co2",
            activity="driving",
            distance_km=distance_km,
            vehicle_type=vehicle_type
        )

        if not result.success:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={"error": result.error}
            )

        return message.create_reply(
            intent=MessageIntent.INFORM,
            content={
                "task": "calculate_emissions",
                **result.data
            }
        )

    def _compare_modes(self, message: Message, content: Dict[str, Any]) -> Message:
        """Compare specific transport modes."""
        distance_km = content.get("distance_km")
        modes = content.get("modes", ["car_gasoline", "bus", "bicycle"])

        if not distance_km:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={"error": "distance_km is required"}
            )

        comparisons = []
        for mode in modes:
            result = self.call_tool(
                "calculate_co2",
                activity="driving",
                distance_km=distance_km,
                vehicle_type=mode
            )

            if result.success:
                comparisons.append({
                    "mode": mode,
                    **result.data
                })

        # Sort by emissions
        comparisons.sort(key=lambda x: x["co2_kg"])

        return message.create_reply(
            intent=MessageIntent.INFORM,
            content={
                "task": "compare_modes",
                "distance_km": distance_km,
                "comparisons": comparisons
            }
        )

    def _generate_recommendation(
        self,
        modes: List[Dict],
        current_mode: str,
        distance_km: float,
        weather: Dict = None
    ) -> str:
        """Generate natural language recommendation using LLM."""
        # Build context
        context = f"Distance: {distance_km} km\nCurrent mode: {current_mode}\n\nOptions:\n"
        for mode in modes[:5]:  # Top 5
            context += f"- {mode['mode_display']}: {mode['co2_formatted']}\n"

        if weather:
            context += f"\nWeather: {weather['temp']}°C, {weather['condition']}"

        # Generate recommendation
        prompt = f"{context}\n\nProvide a clear recommendation for the lowest-carbon commute option, considering practicality and weather. Be specific about CO2 savings."

        recommendation = self.generate_response(
            prompt=prompt,
            context=context,
            use_tools=False
        )

        return recommendation.strip()
