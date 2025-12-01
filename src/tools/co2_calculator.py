"""
CO2 Emissions Calculator Tool

Calculates carbon emissions for various activities using emission factors
from scientific databases (EPA, IPCC, academic research).

This tool is the core calculation engine for all agents.

Example:
    >>> from src.tools.co2_calculator import CO2Calculator
    >>> calc = CO2Calculator()
    >>>
    >>> # Calculate driving emissions
    >>> result = calc.execute(
    ...     activity="driving",
    ...     distance_km=50,
    ...     vehicle_type="car_gasoline"
    ... )
    >>> print(result.data)
    {'co2_kg': 9.6, 'activity': 'driving', 'details': {...}}
"""

from typing import Dict, Any, Optional
import json
from pathlib import Path
from src.core.tool import BaseTool, ToolResult
from src.utils.logger import get_logger
from src.utils.helpers import format_co2

logger = get_logger(__name__)


class CO2Calculator(BaseTool):
    """
    Calculate CO2 emissions for various activities.

    Supports:
    - Transport (driving, flying, public transit)
    - Energy (electricity, heating)
    - Food (meals, ingredients)
    - Household (appliances, water heating)

    Data Source: config/emission_factors.json (EPA, IPCC, LCA studies)
    """

    name = "calculate_co2"
    description = "Calculate CO2 emissions for activities (transport, energy, food)"

    def __init__(self):
        """Initialize CO2 calculator with emission factors."""
        self.emission_factors = self._load_emission_factors()
        logger.info("CO2Calculator initialized with emission factors")

    def _load_emission_factors(self) -> Dict[str, Any]:
        """Load emission factors from JSON file."""
        factors_path = Path("config/emission_factors.json")

        try:
            with open(factors_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load emission factors: {str(e)}")
            return {}

    def execute(
        self,
        activity: str,
        category: Optional[str] = None,
        **kwargs
    ) -> ToolResult:
        """
        Calculate CO2 emissions for an activity.

        Args:
            activity: Activity type (e.g., "driving", "flying", "eating")
            category: Category ("transport", "energy", "food", "household")
            **kwargs: Activity-specific parameters:
                - distance_km: Distance for transport
                - vehicle_type: Type of vehicle (car_gasoline, bus, etc.)
                - food_item: Food type
                - quantity_kg: Food quantity
                - kwh: Energy consumption
                - region: Region for grid mix

        Returns:
            ToolResult with CO2 emissions and details

        Examples:
            >>> # Driving
            >>> calc.execute(
            ...     activity="driving",
            ...     distance_km=50,
            ...     vehicle_type="car_gasoline"
            ... )

            >>> # Food
            >>> calc.execute(
            ...     activity="eating",
            ...     food_item="beef",
            ...     quantity_kg=1.0
            ... )

            >>> # Electricity
            >>> calc.execute(
            ...     activity="electricity",
            ...     kwh=100,
            ...     region="US"
            ... )
        """
        try:
            # Route to specific calculation method
            if activity in ["driving", "flying", "commuting", "travel"]:
                return self._calculate_transport(**kwargs)

            elif activity in ["electricity", "heating", "energy"]:
                return self._calculate_energy(**kwargs)

            elif activity in ["eating", "food", "meal"]:
                return self._calculate_food(**kwargs)

            elif activity in ["appliance", "household"]:
                return self._calculate_household(**kwargs)

            else:
                return ToolResult(
                    success=False,
                    error=f"Unknown activity: {activity}. "
                          f"Supported: driving, flying, electricity, eating, appliance"
                )

        except Exception as e:
            logger.error(f"CO2 calculation failed: {str(e)}", extra={"activity": activity})
            return ToolResult(
                success=False,
                error=f"Calculation error: {str(e)}"
            )

    def _calculate_transport(
        self,
        distance_km: float,
        vehicle_type: str = "car_gasoline",
        **kwargs
    ) -> ToolResult:
        """
        Calculate transport emissions.

        Args:
            distance_km: Distance traveled in km
            vehicle_type: Vehicle type (car_gasoline, bus, bicycle, etc.)

        Returns:
            ToolResult with emissions
        """
        # Get emission factor
        transport_factors = self.emission_factors.get("transport", {})
        factor_data = transport_factors.get(vehicle_type)

        if not factor_data:
            return ToolResult(
                success=False,
                error=f"Unknown vehicle type: {vehicle_type}. "
                      f"Available: {list(transport_factors.keys())}"
            )

        # Calculate emissions
        emission_factor = factor_data["co2_kg_per_km"]
        co2_kg = distance_km * emission_factor

        # Get alternatives for comparison
        alternatives = self._get_transport_alternatives(distance_km, vehicle_type)

        result_data = {
            "co2_kg": round(co2_kg, 3),
            "co2_formatted": format_co2(co2_kg),
            "activity": "transport",
            "vehicle_type": vehicle_type,
            "distance_km": distance_km,
            "emission_factor": emission_factor,
            "description": factor_data.get("description", ""),
            "alternatives": alternatives
        }

        logger.info(
            f"Transport CO2 calculated",
            extra={
                "vehicle": vehicle_type,
                "distance": distance_km,
                "co2": co2_kg
            }
        )

        return ToolResult(success=True, data=result_data)

    def _get_transport_alternatives(
        self,
        distance_km: float,
        current_vehicle: str
    ) -> list:
        """Get alternative transport options with emissions."""
        transport_factors = self.emission_factors.get("transport", {})
        alternatives = []

        # Calculate for common alternatives
        for vehicle, data in transport_factors.items():
            if vehicle != current_vehicle:
                co2 = distance_km * data["co2_kg_per_km"]
                alternatives.append({
                    "vehicle": vehicle,
                    "co2_kg": round(co2, 3),
                    "co2_formatted": format_co2(co2),
                    "description": data.get("description", "")
                })

        # Sort by emissions (lowest first)
        alternatives.sort(key=lambda x: x["co2_kg"])

        return alternatives[:3]  # Top 3 alternatives

    def _calculate_energy(
        self,
        kwh: float,
        energy_type: str = "electricity",
        region: str = "US",
        **kwargs
    ) -> ToolResult:
        """
        Calculate energy emissions.

        Args:
            kwh: Energy consumption in kWh
            energy_type: Type (electricity, natural_gas, heating_oil)
            region: Region code for grid mix (US, UK, UG, etc.)

        Returns:
            ToolResult with emissions
        """
        # Get emission factor based on energy type
        if energy_type == "electricity":
            # Use regional grid mix
            regional_grids = self.emission_factors.get("regional_grids", {})
            grid_data = regional_grids.get(region)

            if not grid_data:
                # Fall back to global average
                grid_data = self.emission_factors["energy"]["electricity"]["grid_average"]
                emission_factor = grid_data["co2_kg_per_kwh"]
                source = "global average"
            else:
                emission_factor = grid_data["co2_kg_per_kwh"]
                source = grid_data["name"]

        else:
            # Other energy types
            energy_factors = self.emission_factors.get("energy", {})
            energy_data = energy_factors.get(energy_type)

            if not energy_data:
                return ToolResult(
                    success=False,
                    error=f"Unknown energy type: {energy_type}"
                )

            emission_factor = energy_data["co2_kg_per_kwh"]
            source = energy_data.get("description", energy_type)

        # Calculate emissions
        co2_kg = kwh * emission_factor

        result_data = {
            "co2_kg": round(co2_kg, 3),
            "co2_formatted": format_co2(co2_kg),
            "activity": "energy",
            "energy_type": energy_type,
            "kwh": kwh,
            "emission_factor": emission_factor,
            "source": source,
            "region": region
        }

        logger.info(
            f"Energy CO2 calculated",
            extra={"type": energy_type, "kwh": kwh, "co2": co2_kg}
        )

        return ToolResult(success=True, data=result_data)

    def _calculate_food(
        self,
        food_item: str,
        quantity_kg: float = 1.0,
        **kwargs
    ) -> ToolResult:
        """
        Calculate food emissions.

        Args:
            food_item: Food type (beef, chicken, vegetables, etc.)
            quantity_kg: Quantity in kg

        Returns:
            ToolResult with emissions
        """
        food_factors = self.emission_factors.get("food", {})
        food_data = food_factors.get(food_item)

        if not food_data:
            return ToolResult(
                success=False,
                error=f"Unknown food item: {food_item}. "
                      f"Available: {list(food_factors.keys())}"
            )

        # Get emission factor (could be per kg or per liter)
        emission_key = [k for k in food_data.keys() if k.startswith('co2_')][0]
        emission_factor = food_data[emission_key]
        unit = "kg" if "kg" in emission_key else "liter"

        # Calculate emissions
        co2_kg = quantity_kg * emission_factor

        # Get lower-carbon alternatives
        alternatives = self._get_food_alternatives(food_item, quantity_kg)

        result_data = {
            "co2_kg": round(co2_kg, 3),
            "co2_formatted": format_co2(co2_kg),
            "activity": "food",
            "food_item": food_item,
            "quantity": quantity_kg,
            "unit": unit,
            "emission_factor": emission_factor,
            "description": food_data.get("description", ""),
            "alternatives": alternatives
        }

        logger.info(
            f"Food CO2 calculated",
            extra={"food": food_item, "quantity": quantity_kg, "co2": co2_kg}
        )

        return ToolResult(success=True, data=result_data)

    def _get_food_alternatives(
        self,
        current_food: str,
        quantity: float
    ) -> list:
        """Get lower-carbon food alternatives."""
        food_factors = self.emission_factors.get("food", {})
        alternatives = []

        # Get current food's emissions
        current_data = food_factors.get(current_food, {})
        if not current_data:
            return []

        current_key = [k for k in current_data.keys() if k.startswith('co2_')][0]
        current_factor = current_data[current_key]
        current_co2 = quantity * current_factor

        # Find alternatives with lower emissions
        for food, data in food_factors.items():
            if food != current_food:
                emission_key = [k for k in data.keys() if k.startswith('co2_')][0]
                factor = data[emission_key]
                co2 = quantity * factor

                if co2 < current_co2:  # Only lower-carbon alternatives
                    alternatives.append({
                        "food": food,
                        "co2_kg": round(co2, 3),
                        "co2_formatted": format_co2(co2),
                        "reduction_percent": round(((current_co2 - co2) / current_co2) * 100, 1),
                        "description": data.get("description", "")
                    })

        # Sort by lowest emissions
        alternatives.sort(key=lambda x: x["co2_kg"])

        return alternatives[:3]  # Top 3 alternatives

    def _calculate_household(
        self,
        appliance: str,
        usage: float,
        **kwargs
    ) -> ToolResult:
        """
        Calculate household appliance emissions.

        Args:
            appliance: Appliance type
            usage: Usage amount (cycles, hours, etc.)

        Returns:
            ToolResult with emissions
        """
        household_factors = self.emission_factors.get("household", {})
        appliance_key = f"appliance_{appliance}"
        appliance_data = household_factors.get(appliance_key)

        if not appliance_data:
            return ToolResult(
                success=False,
                error=f"Unknown appliance: {appliance}"
            )

        # Get emission factor
        emission_key = [k for k in appliance_data.keys() if k.startswith('co2_')][0]
        emission_factor = appliance_data[emission_key]

        # Calculate
        co2_kg = usage * emission_factor

        result_data = {
            "co2_kg": round(co2_kg, 3),
            "co2_formatted": format_co2(co2_kg),
            "activity": "household",
            "appliance": appliance,
            "usage": usage,
            "emission_factor": emission_factor,
            "description": appliance_data.get("description", "")
        }

        return ToolResult(success=True, data=result_data)

    def get_schema(self) -> Dict[str, Any]:
        """Get tool schema for LLM function calling."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "activity": {
                        "type": "string",
                        "description": "Activity type (driving, flying, electricity, eating, appliance)",
                        "enum": ["driving", "flying", "electricity", "eating", "appliance"]
                    },
                    "distance_km": {
                        "type": "number",
                        "description": "Distance in km (for transport)"
                    },
                    "vehicle_type": {
                        "type": "string",
                        "description": "Vehicle type (car_gasoline, bus, bicycle, etc.)"
                    },
                    "kwh": {
                        "type": "number",
                        "description": "Energy consumption in kWh (for energy)"
                    },
                    "food_item": {
                        "type": "string",
                        "description": "Food type (beef, chicken, vegetables, etc.)"
                    },
                    "quantity_kg": {
                        "type": "number",
                        "description": "Food quantity in kg"
                    }
                },
                "required": ["activity"]
            }
        }
