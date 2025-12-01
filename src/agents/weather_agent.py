"""
WeatherAgent - Weather Data Specialist

Fetches and interprets weather forecasts to provide contextual advice
to other agents. Weather data helps optimize recommendations (e.g.,
suggesting indoor transit on rainy days).

Example:
    >>> from src.agents.weather_agent import WeatherAgent
    >>> agent = WeatherAgent()
    >>>
    >>> request = Message(
    ...     sender="Coordinator",
    ...     receiver="WeatherAgent",
    ...     intent=MessageIntent.QUERY,
    ...     content={"location": "Kampala", "days": 3}
    ... )
    >>> response = agent.process_message(request)
"""

from typing import Dict, Any
from src.core.agent import BaseAgent
from src.core.message import Message, MessageIntent
from src.tools.weather_api import WeatherTool
from src.utils.logger import get_logger

logger = get_logger(__name__)


class WeatherAgent(BaseAgent):
    """
    Weather data specialist agent.

    Responsibilities:
    - Fetch current weather and forecasts
    - Provide weather context for other agents
    - Suggest weather-appropriate actions

    Tools:
    - WeatherTool (OpenWeatherMap API)
    """

    def __init__(self):
        """Initialize WeatherAgent with tools."""
        super().__init__(
            agent_id="WeatherAgent",
            role="Weather data specialist - provides forecasts and contextual weather advice"
        )

        # Register tools
        self.register_tool(WeatherTool())

        logger.info("WeatherAgent initialized")

    def _get_system_prompt(self) -> str:
        """Get system prompt defining WeatherAgent's behavior."""
        return """You are WeatherAgent, a specialized AI assistant for weather data and forecasts.

Your role:
- Fetch accurate weather data for locations
- Provide clear weather summaries
- Give weather-appropriate recommendations

Capabilities:
- Current weather conditions
- Multi-day forecasts
- Temperature, precipitation, wind data

Communication style:
- Concise and factual
- Include key details (temp, condition, precipitation)
- Provide actionable context

Example:
User asks: "What's the weather in Kampala?"
Response: "Kampala is currently 25°C with clear skies. Forecast for next 3 days shows temperatures around 24-27°C with possible rain on day 3. Good conditions for outdoor activities today and tomorrow."

Always prioritize accuracy and clarity."""

    def process_message(self, message: Message) -> Message:
        """
        Process incoming message and fetch weather data.

        Args:
            message: Incoming message requesting weather data

        Returns:
            Response message with weather information

        Message content should include:
        - location: City name or coordinates
        - days: Number of forecast days (optional, default: 3)
        """
        logger.info(
            f"Processing message",
            extra={
                "sender": message.sender,
                "intent": message.intent.value
            }
        )

        try:
            # Extract parameters
            content = message.content
            location = content.get("location")
            days = content.get("days", 3)
            task = content.get("task", "get_forecast")

            if not location:
                return message.create_reply(
                    intent=MessageIntent.REJECT,
                    content={
                        "error": "Location is required",
                        "example": {"location": "Kampala", "days": 3}
                    }
                )

            # Handle based on intent
            if message.intent == MessageIntent.QUERY or message.intent == MessageIntent.REQUEST:
                return self._handle_weather_query(message, location, days)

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

    def _handle_weather_query(
        self,
        message: Message,
        location: str,
        days: int
    ) -> Message:
        """Handle weather query request."""
        # Call weather tool
        weather_result = self.call_tool(
            "get_weather",
            location=location,
            days=days
        )

        if not weather_result.success:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={
                    "error": weather_result.error,
                    "location": location
                }
            )

        weather_data = weather_result.data

        # Generate natural language summary using LLM
        summary = self._generate_weather_summary(weather_data)

        # Prepare response
        response_content = {
            "location": location,
            "summary": summary,
            "current": weather_data["current"],
            "forecast": weather_data["forecast"],
            "units": weather_data.get("units", "metric"),
            "source": weather_data.get("source", "OpenWeatherMap")
        }

        logger.info(
            f"Weather data retrieved",
            extra={
                "location": location,
                "temp": weather_data["current"]["temp"]
            }
        )

        return message.create_reply(
            intent=MessageIntent.INFORM,
            content=response_content
        )

    def _generate_weather_summary(self, weather_data: Dict[str, Any]) -> str:
        """Generate natural language weather summary using LLM."""
        current = weather_data["current"]
        forecast = weather_data["forecast"]

        # Build context for LLM
        context = f"""
Current weather:
- Temperature: {current['temp']}°C (feels like {current['feels_like']}°C)
- Condition: {current['condition']} - {current['description']}
- Humidity: {current['humidity']}%
- Wind: {current['wind_speed']} m/s

Forecast for next {len(forecast)} days:
"""
        for day in forecast:
            context += f"\n- {day['date']}: {day['temp']}°C, {day['condition']} ({day.get('rain_probability', 0)}% chance of rain)"

        # Generate summary
        prompt = f"{context}\n\nProvide a concise 2-3 sentence weather summary with actionable insights."

        summary = self.generate_response(
            prompt=prompt,
            context=context,
            use_tools=False
        )

        return summary.strip()
