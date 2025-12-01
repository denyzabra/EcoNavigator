"""
Nutrition/Food Carbon Tool

Looks up carbon emissions for food items using emission factors database.
Helps DietAgent provide meal carbon tracking and plant-based recommendations.

Example:
    >>> from src.tools.nutrition_api import NutritionTool
    >>> nutrition = NutritionTool()
    >>>
    >>> # Look up food carbon
    >>> result = nutrition.execute(food_item="beef", quantity=0.5, unit="kg")
    >>> print(result.data)
    {
        'food': 'beef',
        'co2_kg': 13.5,
        'alternatives': [...]
    }
"""

from typing import Dict, Any, Optional, List
import json
from pathlib import Path
from src.core.tool import BaseTool, ToolResult
from src.utils.logger import get_logger
from src.utils.helpers import format_co2

logger = get_logger(__name__)


class NutritionTool(BaseTool):
    """
    Look up food carbon emissions and get plant-based alternatives.

    Data Source: config/emission_factors.json (LCA studies, academic research)

    Supports:
    - Individual ingredients (beef, chicken, vegetables)
    - Portion sizes
    - Lower-carbon alternatives
    - Plant-based swaps
    """

    name = "get_food_carbon"
    description = "Get carbon emissions for food items and find lower-carbon alternatives"

    def __init__(self):
        """Initialize Nutrition Tool with food emission factors."""
        self.food_factors = self._load_food_factors()
        logger.info(f"NutritionTool initialized with {len(self.food_factors)} food items")

    def _load_food_factors(self) -> Dict[str, Any]:
        """Load food emission factors from JSON."""
        factors_path = Path("config/emission_factors.json")

        try:
            with open(factors_path, 'r') as f:
                data = json.load(f)
                return data.get("food", {})
        except Exception as e:
            logger.error(f"Failed to load food factors: {str(e)}")
            return {}

    def execute(
        self,
        food_item: str,
        quantity: float = 1.0,
        unit: str = "kg",
        get_alternatives: bool = True,
        **kwargs
    ) -> ToolResult:
        """
        Get carbon emissions for a food item.

        Args:
            food_item: Food name (beef, chicken, rice, etc.)
            quantity: Amount
            unit: Unit (kg, g, liter, serving)
            get_alternatives: Whether to include lower-carbon alternatives

        Returns:
            ToolResult with carbon data and alternatives

        Examples:
            >>> # Single ingredient
            >>> nutrition.execute(food_item="beef", quantity=0.5, unit="kg")

            >>> # Dairy
            >>> nutrition.execute(food_item="dairy_milk", quantity=1, unit="liter")

            >>> # With alternatives
            >>> nutrition.execute(food_item="beef", get_alternatives=True)
        """
        try:
            # Normalize food item name (handle variations)
            normalized_food = self._normalize_food_name(food_item)

            # Get food data
            food_data = self.food_factors.get(normalized_food)

            if not food_data:
                # Try fuzzy matching
                matches = self._fuzzy_match_food(food_item)
                if matches:
                    return ToolResult(
                        success=False,
                        error=f"Food '{food_item}' not found. Did you mean: {', '.join(matches[:3])}?"
                    )
                else:
                    return ToolResult(
                        success=False,
                        error=f"Food '{food_item}' not in database. "
                              f"Available: {', '.join(list(self.food_factors.keys())[:5])}..."
                    )

            # Convert units if needed
            quantity_kg = self._convert_to_kg(quantity, unit, food_data)

            # Calculate emissions
            emission_result = self._calculate_food_emissions(
                normalized_food,
                food_data,
                quantity_kg
            )

            # Get alternatives if requested
            alternatives = []
            if get_alternatives:
                alternatives = self._get_alternatives(normalized_food, quantity_kg)

            result_data = {
                **emission_result,
                "food_item": food_item,
                "normalized_name": normalized_food,
                "quantity": quantity,
                "unit": unit,
                "alternatives": alternatives
            }

            logger.info(
                f"Food carbon lookup",
                extra={"food": food_item, "co2": emission_result["co2_kg"]}
            )

            return ToolResult(success=True, data=result_data)

        except Exception as e:
            logger.error(f"Nutrition lookup failed: {str(e)}", extra={"food": food_item})
            return ToolResult(
                success=False,
                error=f"Lookup error: {str(e)}"
            )

    def _normalize_food_name(self, food: str) -> str:
        """Normalize food name to match database keys."""
        # Convert to lowercase, replace spaces with underscores
        normalized = food.lower().strip().replace(" ", "_").replace("-", "_")

        # Handle common variations
        variations = {
            "milk": "dairy_milk",
            "cow_milk": "dairy_milk",
            "soy_milk": "plant_milk",
            "oat_milk": "plant_milk",
            "almond_milk": "plant_milk",
            "meat": "beef",  # Default to beef for generic "meat"
            "fish": "fish_farmed",
            "lentil": "beans_lentils",
            "bean": "beans_lentils",
            "vegetable": "vegetables",
            "fruit": "fruits"
        }

        return variations.get(normalized, normalized)

    def _fuzzy_match_food(self, food: str) -> List[str]:
        """Find similar food items using fuzzy matching."""
        food_lower = food.lower()
        matches = []

        for item in self.food_factors.keys():
            if food_lower in item or item in food_lower:
                matches.append(item)

        return matches

    def _convert_to_kg(
        self,
        quantity: float,
        unit: str,
        food_data: Dict
    ) -> float:
        """Convert quantity to kg."""
        unit_lower = unit.lower()

        conversions = {
            "kg": 1.0,
            "g": 0.001,
            "gram": 0.001,
            "grams": 0.001,
            "lb": 0.453592,
            "lbs": 0.453592,
            "pound": 0.453592,
            "pounds": 0.453592,
            "oz": 0.0283495,
            "ounce": 0.0283495,
            "liter": 1.0,  # For liquids, assume 1L ≈ 1kg
            "l": 1.0,
            "ml": 0.001,
            "serving": 0.15  # Typical serving ~150g
        }

        conversion_factor = conversions.get(unit_lower, 1.0)
        return quantity * conversion_factor

    def _calculate_food_emissions(
        self,
        food_name: str,
        food_data: Dict,
        quantity_kg: float
    ) -> Dict[str, Any]:
        """Calculate emissions for food item."""
        # Get emission factor (could be per kg or per liter)
        emission_key = [k for k in food_data.keys() if k.startswith('co2_')][0]
        emission_factor = food_data[emission_key]

        # Calculate total emissions
        co2_kg = quantity_kg * emission_factor

        return {
            "co2_kg": round(co2_kg, 3),
            "co2_formatted": format_co2(co2_kg),
            "emission_factor": emission_factor,
            "emission_factor_unit": emission_key.replace("co2_", ""),
            "description": food_data.get("description", "")
        }

    def _get_alternatives(
        self,
        current_food: str,
        quantity_kg: float
    ) -> List[Dict[str, Any]]:
        """Get lower-carbon food alternatives."""
        current_data = self.food_factors.get(current_food, {})
        if not current_data:
            return []

        # Get current emissions
        current_key = [k for k in current_data.keys() if k.startswith('co2_')][0]
        current_factor = current_data[current_key]
        current_co2 = quantity_kg * current_factor

        # Find lower-carbon alternatives
        alternatives = []

        for food, data in self.food_factors.items():
            if food != current_food:
                emission_key = [k for k in data.keys() if k.startswith('co2_')][0]
                factor = data[emission_key]
                co2 = quantity_kg * factor

                if co2 < current_co2:  # Only lower-carbon options
                    reduction_percent = ((current_co2 - co2) / current_co2) * 100

                    alternatives.append({
                        "food": food,
                        "food_display": food.replace("_", " ").title(),
                        "co2_kg": round(co2, 3),
                        "co2_formatted": format_co2(co2),
                        "reduction_kg": round(current_co2 - co2, 3),
                        "reduction_percent": round(reduction_percent, 1),
                        "description": data.get("description", ""),
                        "category": self._categorize_food(food)
                    })

        # Sort by emissions (lowest first)
        alternatives.sort(key=lambda x: x["co2_kg"])

        # Prioritize plant-based alternatives for meat/dairy
        if current_food in ["beef", "lamb", "pork", "chicken", "dairy_milk", "cheese"]:
            plant_alternatives = [a for a in alternatives if a["category"] == "plant"]
            other_alternatives = [a for a in alternatives if a["category"] != "plant"]
            alternatives = plant_alternatives + other_alternatives

        return alternatives[:5]  # Top 5 alternatives

    def _categorize_food(self, food: str) -> str:
        """Categorize food item."""
        meat = ["beef", "lamb", "pork", "chicken", "fish_farmed"]
        dairy = ["dairy_milk", "cheese", "eggs"]
        plant = ["beans_lentils", "tofu", "plant_milk", "vegetables", "fruits", "rice", "wheat"]

        if food in meat:
            return "meat"
        elif food in dairy:
            return "dairy"
        elif food in plant:
            return "plant"
        else:
            return "other"

    def list_available_foods(self) -> List[str]:
        """Get list of all available food items."""
        return list(self.food_factors.keys())

    def get_schema(self) -> Dict[str, Any]:
        """Get tool schema for LLM function calling."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "food_item": {
                        "type": "string",
                        "description": "Food name (beef, chicken, rice, milk, etc.)"
                    },
                    "quantity": {
                        "type": "number",
                        "description": "Amount of food",
                        "default": 1.0
                    },
                    "unit": {
                        "type": "string",
                        "description": "Unit (kg, g, liter, serving)",
                        "default": "kg"
                    },
                    "get_alternatives": {
                        "type": "boolean",
                        "description": "Include lower-carbon alternatives",
                        "default": True
                    }
                },
                "required": ["food_item"]
            }
        }
