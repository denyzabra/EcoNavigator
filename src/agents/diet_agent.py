"""
DietAgent - Food Carbon Tracking Specialist

Tracks food carbon emissions, suggests plant-based alternatives,
and helps users make lower-carbon dietary choices.

Example:
    >>> from src.agents.diet_agent import DietAgent
    >>> agent = DietAgent()
    >>>
    >>> request = Message(
    ...     sender="Coordinator",
    ...     receiver="DietAgent",
    ...     intent=MessageIntent.REQUEST,
    ...     content={
    ...         "task": "analyze_meal",
    ...         "foods": [
    ...             {"item": "beef", "quantity": 0.2, "unit": "kg"},
    ...             {"item": "rice", "quantity": 0.15, "unit": "kg"}
    ...         ]
    ...     }
    ... )
    >>> response = agent.process_message(request)
"""

from typing import Dict, Any, List
from src.core.agent import BaseAgent
from src.core.message import Message, MessageIntent
from src.tools.nutrition_api import NutritionTool
from src.tools.co2_calculator import CO2Calculator
from src.utils.logger import get_logger

logger = get_logger(__name__)


class DietAgent(BaseAgent):
    """
    Food carbon tracking specialist agent.

    Responsibilities:
    - Calculate meal and ingredient emissions
    - Suggest lower-carbon food alternatives
    - Track dietary patterns
    - Recommend plant-based swaps

    Tools:
    - NutritionTool (food carbon lookup)
    - CO2Calculator (fallback calculations)
    """

    def __init__(self):
        """Initialize DietAgent with tools."""
        super().__init__(
            agent_id="DietAgent",
            role="Food carbon specialist - helps reduce dietary carbon footprint"
        )

        # Register tools
        self.register_tool(NutritionTool())
        self.register_tool(CO2Calculator())

        logger.info("DietAgent initialized")

    def _get_system_prompt(self) -> str:
        """Get system prompt defining DietAgent's behavior."""
        return """You are DietAgent, a specialized AI assistant for sustainable nutrition and food carbon tracking.

Your role:
- Calculate carbon emissions for meals and ingredients
- Suggest lower-carbon food alternatives
- Encourage plant-based options while respecting preferences
- Provide practical, achievable dietary changes

Capabilities:
- Track carbon footprint of individual foods
- Analyze full meals
- Suggest plant-based swaps
- Compare food carbon impacts

Approach:
- Be respectful of dietary choices and cultures
- Focus on reduction, not perfection
- Highlight plant-based benefits (health + climate)
- Show specific CO2 savings with alternatives

Communication style:
- Supportive and non-judgmental
- Specific numbers with context
- Practical alternatives
- Celebrate small changes

Example:
User: "I eat 200g beef for dinner"
Response: "A 200g beef serving emits 5.4 kg CO₂ - about the same as driving 28 km! Lower-carbon alternatives:
1. Beans/lentils: 0.18 kg CO₂ (-97% emissions, saves 5.22 kg)
2. Chicken: 1.38 kg CO₂ (-74% emissions, saves 4.02 kg)
3. Tofu: 0.40 kg CO₂ (-93% emissions, saves 5.0 kg)

Even swapping beef for chicken once a week saves ~21 kg CO₂ per month!"

Always emphasize positive impact and achievability."""

    def process_message(self, message: Message) -> Message:
        """
        Process diet-related requests.

        Supported tasks:
        - analyze_food: Get emissions for single food
        - analyze_meal: Calculate meal emissions
        - get_alternatives: Find lower-carbon swaps
        - track_diet: Analyze dietary pattern

        Message content should include:
        - task: Type of request
        - food/foods: Food item(s)
        - quantity: Amount
        - unit: Measurement unit
        """
        logger.info(
            f"Processing message",
            extra={"sender": message.sender, "intent": message.intent.value}
        )

        try:
            content = message.content
            task = content.get("task", "analyze_food")

            if message.intent == MessageIntent.REQUEST:
                if task == "analyze_food":
                    return self._analyze_food(message, content)
                elif task == "analyze_meal":
                    return self._analyze_meal(message, content)
                elif task == "get_alternatives":
                    return self._get_alternatives(message, content)
                elif task == "track_diet":
                    return self._track_diet(message, content)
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

    def _analyze_food(self, message: Message, content: Dict[str, Any]) -> Message:
        """Analyze single food item emissions."""
        food_item = content.get("food_item") or content.get("food")
        quantity = content.get("quantity", 1.0)
        unit = content.get("unit", "kg")

        if not food_item:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={"error": "food_item is required"}
            )

        # Get food carbon data
        result = self.call_tool(
            "get_food_carbon",
            food_item=food_item,
            quantity=quantity,
            unit=unit,
            get_alternatives=True
        )

        if not result.success:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={"error": result.error}
            )

        # Generate recommendation
        recommendation = self._generate_food_recommendation(result.data)

        response_content = {
            "task": "analyze_food",
            **result.data,
            "recommendation": recommendation
        }

        logger.info(
            f"Food analyzed",
            extra={"food": food_item, "co2": result.data["co2_kg"]}
        )

        return message.create_reply(
            intent=MessageIntent.INFORM,
            content=response_content
        )

    def _analyze_meal(self, message: Message, content: Dict[str, Any]) -> Message:
        """Analyze complete meal emissions."""
        foods = content.get("foods", [])

        if not foods:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={"error": "foods list is required"}
            )

        # Analyze each food
        meal_items = []
        total_co2 = 0.0

        for food in foods:
            result = self.call_tool(
                "get_food_carbon",
                food_item=food.get("item"),
                quantity=food.get("quantity", 1.0),
                unit=food.get("unit", "kg"),
                get_alternatives=False
            )

            if result.success:
                meal_items.append({
                    "food": food.get("item"),
                    **result.data
                })
                total_co2 += result.data["co2_kg"]

        # Generate meal analysis
        analysis = self._generate_meal_analysis(meal_items, total_co2)

        response_content = {
            "task": "analyze_meal",
            "meal_items": meal_items,
            "total_co2_kg": round(total_co2, 3),
            "total_co2_formatted": f"{total_co2:.2f} kg CO₂",
            "analysis": analysis
        }

        logger.info(
            f"Meal analyzed",
            extra={"items": len(meal_items), "total_co2": total_co2}
        )

        return message.create_reply(
            intent=MessageIntent.INFORM,
            content=response_content
        )

    def _get_alternatives(self, message: Message, content: Dict[str, Any]) -> Message:
        """Get lower-carbon alternatives for a food."""
        food_item = content.get("food_item") or content.get("food")
        quantity = content.get("quantity", 1.0)
        unit = content.get("unit", "kg")

        if not food_item:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={"error": "food_item is required"}
            )

        result = self.call_tool(
            "get_food_carbon",
            food_item=food_item,
            quantity=quantity,
            unit=unit,
            get_alternatives=True
        )

        if not result.success:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={"error": result.error}
            )

        return message.create_reply(
            intent=MessageIntent.INFORM,
            content={
                "task": "get_alternatives",
                "food": food_item,
                "current_co2": result.data["co2_kg"],
                "alternatives": result.data["alternatives"]
            }
        )

    def _track_diet(self, message: Message, content: Dict[str, Any]) -> Message:
        """Track dietary pattern over time."""
        meals = content.get("meals", [])
        period = content.get("period", "week")

        if not meals:
            return message.create_reply(
                intent=MessageIntent.REJECT,
                content={"error": "meals data is required"}
            )

        # Analyze each meal and sum emissions
        total_co2 = 0.0
        meal_summaries = []

        for meal in meals:
            foods = meal.get("foods", [])
            meal_co2 = 0.0

            for food in foods:
                result = self.call_tool(
                    "get_food_carbon",
                    food_item=food.get("item"),
                    quantity=food.get("quantity", 1.0),
                    unit=food.get("unit", "kg"),
                    get_alternatives=False
                )

                if result.success:
                    meal_co2 += result.data["co2_kg"]

            meal_summaries.append({
                "date": meal.get("date"),
                "co2_kg": round(meal_co2, 3)
            })
            total_co2 += meal_co2

        # Generate tracking summary
        summary = self._generate_diet_summary(meal_summaries, total_co2, period)

        return message.create_reply(
            intent=MessageIntent.INFORM,
            content={
                "task": "track_diet",
                "period": period,
                "total_co2_kg": round(total_co2, 3),
                "meals": meal_summaries,
                "summary": summary
            }
        )

    def _generate_food_recommendation(self, food_data: Dict[str, Any]) -> str:
        """Generate natural language recommendation for a food."""
        context = f"""
Food: {food_data['food_item']}
Quantity: {food_data['quantity']} {food_data['unit']}
CO₂ emissions: {food_data['co2_formatted']}

Lower-carbon alternatives:
"""
        for alt in food_data.get('alternatives', [])[:3]:
            context += f"\n- {alt['food_display']}: {alt['co2_formatted']} (saves {alt['reduction_percent']}%)"

        prompt = f"{context}\n\nProvide a supportive recommendation for lower-carbon food choices. Be specific about CO₂ savings and practical."

        recommendation = self.generate_response(
            prompt=prompt,
            context=context,
            use_tools=False
        )

        return recommendation.strip()

    def _generate_meal_analysis(self, items: List[Dict], total_co2: float) -> str:
        """Generate meal analysis using LLM."""
        context = f"Meal analysis:\nTotal CO₂: {total_co2:.2f} kg\n\nBreakdown:\n"
        for item in items:
            context += f"- {item['food_item']}: {item['co2_formatted']}\n"

        prompt = f"{context}\n\nProvide brief meal analysis highlighting highest-impact items and suggesting one swap."

        analysis = self.generate_response(
            prompt=prompt,
            context=context,
            use_tools=False
        )

        return analysis.strip()

    def _generate_diet_summary(
        self,
        meals: List[Dict],
        total_co2: float,
        period: str
    ) -> str:
        """Generate dietary pattern summary."""
        context = f"Dietary tracking for {period}:\n"
        context += f"Total CO₂: {total_co2:.2f} kg\n"
        context += f"Number of meals: {len(meals)}\n"
        context += f"Average per meal: {total_co2/len(meals):.2f} kg\n"

        prompt = f"{context}\n\nProvide encouraging summary with one actionable tip for reduction."

        summary = self.generate_response(
            prompt=prompt,
            context=context,
            use_tools=False
        )

        return summary.strip()
