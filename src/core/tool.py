"""
Model Context Protocol (MCP) Tool Interface

This module defines the base tool interface for EcoNavigator. Tools are
external functions/APIs that agents can call to perform actions or retrieve
data (e.g., calculate CO2, fetch weather, query databases).

Key Concepts:
- Tools are atomic operations with clear inputs/outputs
- Each tool returns a ToolResult with success/error status
- Tools register their schemas for LLM function calling
- MCP standardizes how agents invoke tools

Example:
    >>> class WeatherTool(BaseTool):
    ...     name = "get_weather"
    ...     description = "Fetch weather forecast for a location"
    ...
    ...     def execute(self, location: str, days: int = 5):
    ...         # Call weather API
    ...         return ToolResult(success=True, data={...})
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, List
from pydantic import BaseModel, Field


class ToolParameter(BaseModel):
    """
    Tool parameter schema for function calling.

    Defines a single parameter that a tool accepts.
    """
    name: str = Field(..., description="Parameter name")
    type: str = Field(..., description="Parameter type (string, number, boolean, object, array)")
    description: str = Field(..., description="Parameter description")
    required: bool = Field(default=True, description="Whether parameter is required")
    enum: Optional[List[Any]] = Field(default=None, description="Allowed values (if applicable)")


class ToolResult(BaseModel):
    """
    Standardized tool execution result.

    Attributes:
        success: Whether tool executed successfully
        data: Result data (if successful)
        error: Error message (if failed)
        metadata: Additional context (execution time, API calls, etc.)

    Example:
        >>> # Successful execution
        >>> result = ToolResult(
        ...     success=True,
        ...     data={"co2_kg": 12.5, "mode": "car"},
        ...     metadata={"execution_time_ms": 150}
        ... )

        >>> # Failed execution
        >>> result = ToolResult(
        ...     success=False,
        ...     error="API rate limit exceeded",
        ...     metadata={"retry_after": 60}
        ... )
    """
    success: bool = Field(..., description="Execution success status")
    data: Optional[Dict[str, Any]] = Field(default=None, description="Result data")
    error: Optional[str] = Field(default=None, description="Error message if failed")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    def __str__(self) -> str:
        """Human-readable result representation."""
        if self.success:
            return f"ToolResult[SUCCESS]: {self.data}"
        else:
            return f"ToolResult[ERROR]: {self.error}"


class BaseTool(ABC):
    """
    Base class for all MCP tools.

    All tools must implement:
    - name: Unique tool identifier
    - description: What the tool does
    - execute(): Main execution logic

    Tools optionally define:
    - get_schema(): Parameter schema for LLM function calling

    Example:
        >>> class CO2Calculator(BaseTool):
        ...     name = "calculate_co2"
        ...     description = "Calculate CO2 emissions for an activity"
        ...
        ...     def get_schema(self):
        ...         return {
        ...             "name": self.name,
        ...             "description": self.description,
        ...             "parameters": [
        ...                 ToolParameter(
        ...                     name="activity",
        ...                     type="string",
        ...                     description="Activity type (driving, flying, etc.)"
        ...                 ),
        ...                 ToolParameter(
        ...                     name="distance_km",
        ...                     type="number",
        ...                     description="Distance in kilometers"
        ...                 )
        ...             ]
        ...         }
        ...
        ...     def execute(self, activity: str, distance_km: float, **kwargs):
        ...         # Calculate emissions
        ...         co2 = distance_km * emission_factor[activity]
        ...         return ToolResult(success=True, data={"co2_kg": co2})
    """

    # Subclasses must define these
    name: str = ""
    description: str = ""

    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """
        Execute the tool with given parameters.

        Args:
            **kwargs: Tool-specific parameters

        Returns:
            ToolResult with success status and data/error

        Raises:
            Should catch exceptions and return ToolResult with error
        """
        pass

    def get_schema(self) -> Dict[str, Any]:
        """
        Get tool schema for LLM function calling.

        Returns JSON schema compatible with Gemini/OpenAI function calling.
        Override this to define your tool's parameters.

        Returns:
            Schema dictionary with name, description, and parameters
        """
        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }

    def __str__(self) -> str:
        """Human-readable tool representation."""
        return f"Tool[{self.name}]: {self.description}"


class ToolRegistry:
    """
    Registry for managing available tools.

    Allows agents to discover and invoke tools by name.
    Maintains a central catalog of all MCP tools.

    Example:
        >>> registry = ToolRegistry()
        >>> registry.register(CO2Calculator())
        >>> registry.register(WeatherTool())
        >>>
        >>> # Agent looks up tool
        >>> tool = registry.get_tool("calculate_co2")
        >>> result = tool.execute(activity="driving", distance_km=50)
    """

    def __init__(self):
        """Initialize empty tool registry."""
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """
        Register a tool in the registry.

        Args:
            tool: Tool instance to register

        Raises:
            ValueError: If tool with same name already exists
        """
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' already registered")
        self._tools[tool.name] = tool

    def get_tool(self, name: str) -> Optional[BaseTool]:
        """
        Get tool by name.

        Args:
            name: Tool name

        Returns:
            Tool instance or None if not found
        """
        return self._tools.get(name)

    def list_tools(self) -> List[str]:
        """Get list of all registered tool names."""
        return list(self._tools.keys())

    def get_all_schemas(self) -> List[Dict[str, Any]]:
        """
        Get schemas for all registered tools.

        Useful for passing to LLM as available functions.

        Returns:
            List of tool schemas
        """
        return [tool.get_schema() for tool in self._tools.values()]

    def __str__(self) -> str:
        """Human-readable registry representation."""
        return f"ToolRegistry: {len(self._tools)} tools registered"
