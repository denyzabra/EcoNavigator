"""
EnergyAgent - Home Energy Efficiency Specialist

Provides home energy usage analysis and efficiency tips.
Uses simulated/user-input data (no hardware required).

Example:
    >>> from src.agents.energy_agent import EnergyAgent
    >>> agent = EnergyAgent()
    >>>
    >>> request = Message(
    ...     sender="Coordinator",
    ...     receiver="EnergyAgent",
    ...     intent=MessageIntent.REQUEST,
    ...     content={
    ...         "task": "analyze_usage",
    ...         "monthly_kwh": 350,
    ...         "region": "US"
    ...     }
    ... )
    >>> response = agent.process_message(request)
"""

from typing import Dict, Any
from src.core.agent import BaseAgent
from src.core.message import Message, MessageIntent
from src.tools.co2_calculator import CO2Calculator
from src.utils.logger import get_logger

logger = get_logger(__name__)


class EnergyAgent(BaseAgent):
    """
    Home energy efficiency specialist agent.

    Responsibilities:
    - Analyze home energy usage
    - Calculate electricity emissions (region-specific)
    - Suggest efficiency improvements
    - Provide cost-saving tips

    Tools:
    - CO2Calculator (energy emissions)

    Note: Uses simulated/user-input data (no IoT hardware)
    """

    def __init__(self):
        """Initialize EnergyAgent with tools."""
        super().__init__(
            agent_id="EnergyAgent",
            role="Home energy specialist - optimizes energy usage and reduces emissions"
        )

        # Register tools
        self.register_tool(CO2Calculator())

        logger.info("EnergyAgent initialized")

    def _get_system_prompt(self) -> str:
        """Get system prompt defining EnergyAgent's behavior."""
        return """You are EnergyAgent, a specialized AI assistant for home energy efficiency and carbon reduction.

Your role:
- Analyze home energy usage patterns
- Calculate energy-related CO₂ emissions
- Suggest practical efficiency improvements
- Provide cost-saving + carbon-reducing tips

Capabilities:
- Calculate emissions from electricity usage
- Regional grid mix awareness (coal vs renewables)
- Appliance-specific advice
- Heating/cooling optimization
- Smart scheduling recommendations

Approach:
- Focus on cost-effective changes (LED bulbs, thermostat settings)
- Prioritize high-impact, low-effort actions
- Consider regional context (grid mix varies)
- Balance comfort and efficiency

Communication style:
- Practical and actionable
- Specific numbers (kWh, CO₂, $ savings)
- Prioritized recommendations (biggest impact first)
- Encouraging

Example:
User: "I use 400 kWh/month in the US"
Response: "400 kWh/month emits ~167 kg CO₂ (US grid average). This is slightly above average for a household. Top efficiency tips:
1. LED bulbs: Save 80% lighting energy (~30 kWh/month, -12.5 kg CO₂)
2. Smart thermostat: Reduce heating/cooling 10-15% (~40 kWh/month, -16.7 kg CO₂)
3. Unplug devices: Eliminate phantom load (~15 kWh/month, -6.3 kg CO₂)

Total potential savings: 85 kWh/month (-35 kg CO₂, ~$10/month)"

Always provide specific, achievable recommendations."""

    def process_message(self, message: Message) -> Message:
        """
        Process energy-related requests.

        Supported tasks:
        - analyze_usage: Analyze monthly energy consumption
        - estimate_usage: Estimate based on home characteristics
        - get_tips: Get efficiency recommendations
        - calculate_savings: Calculate potential savings

        Message content should include:
        - task: Type of request
        - monthly_kwh: Monthly consumption (optional)
        - region: Region code (US, UK, UG, etc.)
        - home_size: Home size for estimation
        """
        logger.info(
            f"Processing message",
            extra={"sender": message.sender, "intent": message.intent.value}
        )

        try:
            content = message.content
            task = content.get("task", "analyze_usage")

            if message.intent == MessageIntent.REQUEST:
                if task == "analyze_usage":
                    return self._analyze_usage(message, content)
                elif task == "estimate_usage":
                    return self._estimate_usage(message, content)
                elif task == "get_tips":
                    return self._get_tips(message, content)
                elif task == "calculate_savings":
                    return self._calculate_savings(message, content)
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

    def _analyze_usage(self, message: Message, content: Dict[str, Any]) -> Message:
        """Analyze monthly energy usage."""
        monthly_kwh = content.get("monthly_kwh")
        region = content.get("region", "US")

        if not monthly_kwh:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={
                    "error": "monthly_kwh is required",
                    "example": {"monthly_kwh": 350, "region": "US"}
                }
            )

        # Calculate emissions
        result = self.call_tool(
            "calculate_co2",
            activity="electricity",
            kwh=monthly_kwh,
            region=region
        )

        if not result.success:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={"error": result.error}
            )

        # Get efficiency recommendations
        tips = self._generate_efficiency_tips(monthly_kwh, region)

        # Generate analysis
        analysis = self._generate_usage_analysis(monthly_kwh, result.data, tips)

        response_content = {
            "task": "analyze_usage",
            "monthly_kwh": monthly_kwh,
            "region": region,
            **result.data,
            "tips": tips,
            "analysis": analysis
        }

        logger.info(
            f"Energy usage analyzed",
            extra={"kwh": monthly_kwh, "co2": result.data["co2_kg"]}
        )

        return message.create_reply(
            intent=MessageIntent.INFORM,
            content=response_content
        )

    def _estimate_usage(self, message: Message, content: Dict[str, Any]) -> Message:
        """Estimate energy usage based on home characteristics."""
        home_size_sqm = content.get("home_size_sqm")
        occupants = content.get("occupants", 2)
        region = content.get("region", "US")

        if not home_size_sqm:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={"error": "home_size_sqm is required"}
            )

        # Estimate monthly kWh (rough formula)
        # Base: 200 kWh + (home_size_sqm * 0.5) + (occupants * 50)
        estimated_kwh = 200 + (home_size_sqm * 0.5) + (occupants * 50)

        # Calculate emissions
        result = self.call_tool(
            "calculate_co2",
            activity="electricity",
            kwh=estimated_kwh,
            region=region
        )

        response_content = {
            "task": "estimate_usage",
            "estimated_monthly_kwh": round(estimated_kwh, 1),
            "home_size_sqm": home_size_sqm,
            "occupants": occupants,
            "region": region,
            **result.data,
            "note": "This is an estimate. Actual usage varies by appliances, habits, and climate."
        }

        return message.create_reply(
            intent=MessageIntent.INFORM,
            content=response_content
        )

    def _get_tips(self, message: Message, content: Dict[str, Any]) -> Message:
        """Get energy efficiency tips."""
        monthly_kwh = content.get("monthly_kwh", 350)
        region = content.get("region", "US")

        tips = self._generate_efficiency_tips(monthly_kwh, region)

        return message.create_reply(
            intent=MessageIntent.INFORM,
            content={
                "task": "get_tips",
                "tips": tips
            }
        )

    def _calculate_savings(self, message: Message, content: Dict[str, Any]) -> Message:
        """Calculate potential savings from efficiency measures."""
        monthly_kwh = content.get("monthly_kwh", 350)
        region = content.get("region", "US")
        measures = content.get("measures", ["led_bulbs", "smart_thermostat", "unplug_devices"])

        # Define savings potential for each measure
        savings_db = {
            "led_bulbs": {"kwh_saved": 30, "description": "Replace incandescent with LED"},
            "smart_thermostat": {"kwh_saved": 40, "description": "Optimize heating/cooling"},
            "unplug_devices": {"kwh_saved": 15, "description": "Eliminate phantom load"},
            "efficient_appliances": {"kwh_saved": 50, "description": "Energy Star appliances"},
            "insulation": {"kwh_saved": 60, "description": "Better insulation"},
            "solar_panels": {"kwh_saved": monthly_kwh * 0.5, "description": "Rooftop solar (50% offset)"}
        }

        total_saved_kwh = 0
        measure_details = []

        for measure in measures:
            if measure in savings_db:
                saved = savings_db[measure]["kwh_saved"]
                total_saved_kwh += saved

                # Calculate CO2 reduction
                co2_result = self.call_tool(
                    "calculate_co2",
                    activity="electricity",
                    kwh=saved,
                    region=region
                )

                measure_details.append({
                    "measure": measure,
                    "description": savings_db[measure]["description"],
                    "kwh_saved": saved,
                    "co2_saved_kg": co2_result.data["co2_kg"] if co2_result.success else 0,
                    "estimated_cost_savings_usd": saved * 0.12  # ~$0.12/kWh average
                })

        # Total CO2 savings
        total_co2_result = self.call_tool(
            "calculate_co2",
            activity="electricity",
            kwh=total_saved_kwh,
            region=region
        )

        return message.create_reply(
            intent=MessageIntent.INFORM,
            content={
                "task": "calculate_savings",
                "measures": measure_details,
                "total_kwh_saved": round(total_saved_kwh, 1),
                "total_co2_saved_kg": total_co2_result.data["co2_kg"] if total_co2_result.success else 0,
                "total_cost_savings_usd": round(total_saved_kwh * 0.12, 2)
            }
        )

    def _generate_efficiency_tips(self, monthly_kwh: float, region: str) -> list:
        """Generate prioritized efficiency tips."""
        tips = [
            {
                "priority": 1,
                "category": "Lighting",
                "tip": "Switch to LED bulbs",
                "savings_kwh": 30,
                "impact": "high",
                "effort": "low",
                "cost": "low"
            },
            {
                "priority": 2,
                "category": "HVAC",
                "tip": "Install smart thermostat and optimize settings",
                "savings_kwh": 40,
                "impact": "high",
                "effort": "medium",
                "cost": "medium"
            },
            {
                "priority": 3,
                "category": "Phantom Load",
                "tip": "Unplug devices when not in use or use smart power strips",
                "savings_kwh": 15,
                "impact": "medium",
                "effort": "low",
                "cost": "low"
            },
            {
                "priority": 4,
                "category": "Appliances",
                "tip": "Upgrade to Energy Star certified appliances",
                "savings_kwh": 50,
                "impact": "high",
                "effort": "high",
                "cost": "high"
            },
            {
                "priority": 5,
                "category": "Insulation",
                "tip": "Improve home insulation and seal air leaks",
                "savings_kwh": 60,
                "impact": "high",
                "effort": "high",
                "cost": "high"
            }
        ]

        return tips

    def _generate_usage_analysis(
        self,
        monthly_kwh: float,
        emissions_data: Dict,
        tips: list
    ) -> str:
        """Generate natural language usage analysis."""
        context = f"""
Monthly usage: {monthly_kwh} kWh
CO₂ emissions: {emissions_data['co2_formatted']}
Grid source: {emissions_data.get('source', 'grid average')}

Top efficiency tips:
"""
        for tip in tips[:3]:
            context += f"\n- {tip['tip']}: Save ~{tip['savings_kwh']} kWh/month"

        prompt = f"{context}\n\nProvide brief analysis of energy usage with encouraging recommendations. Be specific about potential savings."

        analysis = self.generate_response(
            prompt=prompt,
            context=context,
            use_tools=False
        )

        return analysis.strip()
