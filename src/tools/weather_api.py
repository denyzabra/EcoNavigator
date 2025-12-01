"""
Weather API Tool

Fetches weather data from OpenWeatherMap API for contextual recommendations.
Agents use weather data to provide smart advice (e.g., "It's raining, take the bus").

Example:
    >>> from src.tools.weather_api import WeatherTool
    >>> weather = WeatherTool()
    >>>
    >>> # Get current weather
    >>> result = weather.execute(location="Kampala", days=3)
    >>> print(result.data)
    {
        'current': {'temp': 25, 'condition': 'clear'},
        'forecast': [...]
    }
"""

from typing import Dict, Any, Optional
import requests
from src.core.tool import BaseTool, ToolResult
from config.settings import OPENWEATHER_API_KEY
from src.utils.logger import get_logger

logger = get_logger(__name__)


class WeatherTool(BaseTool):
    """
    Fetch weather data from OpenWeatherMap API.

    Provides:
    - Current weather conditions
    - Multi-day forecast
    - Temperature, precipitation, wind

    Used by agents for contextual advice (e.g., rainy day → suggest indoor transit).
    """

    name = "get_weather"
    description = "Get weather forecast for a location"

    def __init__(self):
        """Initialize Weather Tool with API key."""
        self.api_key = OPENWEATHER_API_KEY
        self.base_url = "https://api.openweathermap.org/data/2.5"

        if not self.api_key or self.api_key == "your_openweather_key_here":
            logger.warning("OpenWeatherMap API key not configured - will return mock data")
            self.use_mock = True
        else:
            self.use_mock = False
            logger.info("WeatherTool initialized with API key")

    def execute(
        self,
        location: str,
        days: int = 5,
        units: str = "metric",
        **kwargs
    ) -> ToolResult:
        """
        Get weather forecast for a location.

        Args:
            location: City name or coordinates (e.g., "Kampala" or "0.3476,32.5825")
            days: Number of forecast days (1-5, default: 5)
            units: Unit system ("metric" for Celsius, "imperial" for Fahrenheit)

        Returns:
            ToolResult with weather data

        Example:
            >>> result = weather.execute(location="Kampala", days=3)
            >>> print(result.data['current']['temp'])
            25
        """
        # Use mock data if API key not configured
        if self.use_mock:
            return self._get_mock_weather(location, days)

        try:
            # Get current weather
            current_weather = self._get_current_weather(location, units)

            if not current_weather:
                return ToolResult(
                    success=False,
                    error=f"Could not fetch weather for location: {location}"
                )

            # Get forecast
            forecast = self._get_forecast(location, days, units)

            result_data = {
                "location": location,
                "current": current_weather,
                "forecast": forecast,
                "units": units,
                "source": "OpenWeatherMap"
            }

            logger.info(
                f"Weather fetched",
                extra={"location": location, "temp": current_weather.get("temp")}
            )

            return ToolResult(success=True, data=result_data)

        except Exception as e:
            logger.error(f"Weather API error: {str(e)}", extra={"location": location})
            return ToolResult(
                success=False,
                error=f"Weather API error: {str(e)}"
            )

    def _get_current_weather(
        self,
        location: str,
        units: str
    ) -> Optional[Dict[str, Any]]:
        """Get current weather from OpenWeatherMap."""
        url = f"{self.base_url}/weather"

        params = {
            "q": location,
            "appid": self.api_key,
            "units": units
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            return {
                "temp": round(data["main"]["temp"], 1),
                "feels_like": round(data["main"]["feels_like"], 1),
                "temp_min": round(data["main"]["temp_min"], 1),
                "temp_max": round(data["main"]["temp_max"], 1),
                "humidity": data["main"]["humidity"],
                "condition": data["weather"][0]["main"],
                "description": data["weather"][0]["description"],
                "wind_speed": round(data["wind"]["speed"], 1),
                "clouds": data["clouds"]["all"]
            }

        except requests.exceptions.RequestException as e:
            logger.error(f"Current weather API error: {str(e)}")
            return None

    def _get_forecast(
        self,
        location: str,
        days: int,
        units: str
    ) -> list:
        """Get weather forecast from OpenWeatherMap."""
        url = f"{self.base_url}/forecast"

        params = {
            "q": location,
            "appid": self.api_key,
            "units": units,
            "cnt": days * 8  # 8 forecasts per day (3-hour intervals)
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            # Parse forecast data
            forecast = []
            for item in data["list"][:days * 8:8]:  # One per day (noon forecast)
                forecast.append({
                    "date": item["dt_txt"].split(" ")[0],
                    "temp": round(item["main"]["temp"], 1),
                    "condition": item["weather"][0]["main"],
                    "description": item["weather"][0]["description"],
                    "humidity": item["main"]["humidity"],
                    "wind_speed": round(item["wind"]["speed"], 1),
                    "rain_probability": item.get("pop", 0) * 100  # Probability of precipitation
                })

            return forecast

        except requests.exceptions.RequestException as e:
            logger.error(f"Forecast API error: {str(e)}")
            return []

    def _get_mock_weather(self, location: str, days: int) -> ToolResult:
        """Return mock weather data when API key not configured."""
        logger.info(f"Returning mock weather data for {location}")

        mock_data = {
            "location": location,
            "current": {
                "temp": 25.0,
                "feels_like": 26.0,
                "temp_min": 22.0,
                "temp_max": 28.0,
                "humidity": 70,
                "condition": "Clear",
                "description": "clear sky",
                "wind_speed": 3.5,
                "clouds": 10
            },
            "forecast": [
                {
                    "date": f"2025-12-{i+2:02d}",
                    "temp": 25.0 + i,
                    "condition": "Clear" if i % 2 == 0 else "Clouds",
                    "description": "partly cloudy",
                    "humidity": 65,
                    "wind_speed": 4.0,
                    "rain_probability": 10 * i
                }
                for i in range(days)
            ],
            "units": "metric",
            "source": "Mock Data (API key not configured)"
        }

        return ToolResult(
            success=True,
            data=mock_data,
            metadata={"mock": True, "reason": "API key not configured"}
        )

    def get_schema(self) -> Dict[str, Any]:
        """Get tool schema for LLM function calling."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "City name or coordinates (e.g., 'Kampala' or '0.3476,32.5825')"
                    },
                    "days": {
                        "type": "integer",
                        "description": "Number of forecast days (1-5)",
                        "default": 5
                    },
                    "units": {
                        "type": "string",
                        "description": "Unit system: 'metric' (Celsius) or 'imperial' (Fahrenheit)",
                        "enum": ["metric", "imperial"],
                        "default": "metric"
                    }
                },
                "required": ["location"]
            }
        }
