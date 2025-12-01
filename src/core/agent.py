"""
Base Agent Class for Multi-Agent System

This module defines the BaseAgent class that all specialized agents inherit from.
Agents are autonomous entities that can:
- Receive and send messages (A2A communication)
- Use tools via MCP interface
- Interact with LLMs (Gemini API)
- Maintain memory and context

Key Concepts:
- Each agent has a unique ID and role
- Agents process messages and generate responses
- Agents can call tools to perform actions
- Agents use LLMs for reasoning and decision-making

Example:
    >>> class WeatherAgent(BaseAgent):
    ...     def __init__(self):
    ...         super().__init__(
    ...             agent_id="WeatherAgent",
    ...             role="Weather data provider"
    ...         )
    ...
    ...     def process_message(self, message: Message) -> Message:
    ...         # Handle weather requests
    ...         ...
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
import google.generativeai as genai
from config.settings import GEMINI_API_KEY, GEMINI_MODEL_NAME, GEMINI_TEMPERATURE
from .message import Message, MessageIntent
from .tool import BaseTool, ToolRegistry, ToolResult


# Configure Gemini API
genai.configure(api_key=GEMINI_API_KEY)


class BaseAgent(ABC):
    """
    Base class for all EcoNavigator agents.

    All agents must implement:
    - process_message(): Handle incoming messages
    - _get_system_prompt(): Define agent's role and instructions

    Agents inherit:
    - LLM integration (Gemini API)
    - Tool calling capabilities (MCP)
    - Message sending/receiving (A2A)
    - Memory access (context management)

    Attributes:
        agent_id: Unique identifier for this agent
        role: Agent's role/responsibility description
        model: Gemini model instance
        tools: Tool registry for this agent
        message_history: Recent messages for context

    Example:
        >>> agent = CommuteAgent()
        >>> request = Message(
        ...     sender="Coordinator",
        ...     receiver="CommuteAgent",
        ...     intent=MessageIntent.REQUEST,
        ...     content={"task": "plan_commute", "location": "Kampala"}
        ... )
        >>> response = agent.process_message(request)
        >>> print(response.content)
        {'options': [...], 'recommendation': 'bus'}
    """

    def __init__(
        self,
        agent_id: str,
        role: str,
        model_name: str = GEMINI_MODEL_NAME,
        temperature: float = GEMINI_TEMPERATURE
    ):
        """
        Initialize base agent.

        Args:
            agent_id: Unique agent identifier (e.g., "CommuteAgent")
            role: Agent's role description (e.g., "Travel emissions specialist")
            model_name: Gemini model to use
            temperature: LLM temperature (0.0-1.0, higher = more creative)
        """
        self.agent_id = agent_id
        self.role = role
        self.model_name = model_name
        self.temperature = temperature

        # Initialize Gemini model
        self.model = genai.GenerativeModel(
            model_name=model_name,
            generation_config={
                "temperature": temperature,
                "top_p": 0.95,
                "top_k": 40,
                "max_output_tokens": 2048,
            }
        )

        # Tool registry for this agent
        self.tools = ToolRegistry()

        # Message history for context (short-term memory)
        self.message_history: List[Message] = []

        # Agent-specific context (for RAG retrieval results, etc.)
        self.context: Dict[str, Any] = {}

    @abstractmethod
    def process_message(self, message: Message) -> Message:
        """
        Process an incoming message and generate a response.

        This is the main entry point for agent interaction.
        Subclasses must implement their message handling logic.

        Args:
            message: Incoming message from another agent

        Returns:
            Response message

        Example:
            >>> def process_message(self, message: Message) -> Message:
            ...     if message.intent == MessageIntent.REQUEST:
            ...         # Handle request
            ...         result = self._perform_task(message.content)
            ...         return message.create_reply(
            ...             intent=MessageIntent.INFORM,
            ...             content=result
            ...         )
        """
        pass

    @abstractmethod
    def _get_system_prompt(self) -> str:
        """
        Get the system prompt that defines this agent's behavior.

        This prompt is prepended to all LLM calls to set the agent's role,
        capabilities, and instructions.

        Returns:
            System prompt string

        Example:
            >>> def _get_system_prompt(self) -> str:
            ...     return '''
            ...     You are CommuteAgent, an AI assistant specialized in sustainable travel.
            ...     Your role: Analyze commuting patterns and suggest low-carbon alternatives.
            ...
            ...     Capabilities:
            ...     - Calculate CO2 emissions for different transport modes
            ...     - Suggest optimal routes using public transit, biking, walking
            ...     - Factor in weather conditions and user preferences
            ...
            ...     Always prioritize: Safety, practicality, then emissions reduction.
            ...     '''
        """
        pass

    def register_tool(self, tool: BaseTool) -> None:
        """
        Register a tool for this agent to use.

        Args:
            tool: Tool instance to register

        Example:
            >>> agent = CommuteAgent()
            >>> agent.register_tool(CO2Calculator())
            >>> agent.register_tool(RoutePlanner())
        """
        self.tools.register(tool)

    def call_tool(self, tool_name: str, **kwargs) -> ToolResult:
        """
        Call a registered tool by name.

        Args:
            tool_name: Name of the tool to call
            **kwargs: Tool-specific parameters

        Returns:
            ToolResult with success status and data/error

        Example:
            >>> result = agent.call_tool(
            ...     "calculate_co2",
            ...     activity="driving",
            ...     distance_km=50,
            ...     vehicle_type="gasoline"
            ... )
            >>> if result.success:
            ...     print(f"Emissions: {result.data['co2_kg']} kg")
        """
        tool = self.tools.get_tool(tool_name)
        if not tool:
            return ToolResult(
                success=False,
                error=f"Tool '{tool_name}' not found in registry"
            )

        try:
            return tool.execute(**kwargs)
        except Exception as e:
            return ToolResult(
                success=False,
                error=f"Tool execution failed: {str(e)}"
            )

    def generate_response(
        self,
        prompt: str,
        context: Optional[str] = None,
        use_tools: bool = False
    ) -> str:
        """
        Generate a response using the LLM.

        Args:
            prompt: User prompt/query
            context: Optional additional context to include
            use_tools: Whether to enable function calling (for tools)

        Returns:
            LLM-generated response text

        Example:
            >>> response = agent.generate_response(
            ...     prompt="What's the best way to commute 10km in Kampala?",
            ...     context="User prefers low cost. Weather: sunny.",
            ...     use_tools=False
            ... )
        """
        # Build full prompt with system instructions
        system_prompt = self._get_system_prompt()
        full_prompt = f"{system_prompt}\n\n"

        if context:
            full_prompt += f"<Context>\n{context}\n</Context>\n\n"

        full_prompt += f"<Task>\n{prompt}\n</Task>"

        # Generate response
        try:
            if use_tools and self.tools.list_tools():
                # TODO: Implement function calling with tools
                # For now, just use standard generation
                response = self.model.generate_content(full_prompt)
            else:
                response = self.model.generate_content(full_prompt)

            return response.text

        except Exception as e:
            return f"Error generating response: {str(e)}"

    def send_message(
        self,
        receiver: str,
        intent: MessageIntent,
        content: Dict[str, Any],
        thread_id: Optional[str] = None
    ) -> Message:
        """
        Create and send a message to another agent.

        Args:
            receiver: Receiver agent ID
            intent: Message intent
            content: Message content
            thread_id: Optional conversation thread ID

        Returns:
            The created message

        Example:
            >>> agent.send_message(
            ...     receiver="WeatherAgent",
            ...     intent=MessageIntent.QUERY,
            ...     content={"location": "Kampala", "days": 3}
            ... )
        """
        message = Message(
            sender=self.agent_id,
            receiver=receiver,
            intent=intent,
            content=content,
            thread_id=thread_id
        )

        # Store in history
        self.message_history.append(message)

        return message

    def add_to_history(self, message: Message) -> None:
        """
        Add a message to the agent's history.

        Args:
            message: Message to add
        """
        self.message_history.append(message)

    def get_recent_history(self, limit: int = 10) -> List[Message]:
        """
        Get recent messages from history.

        Args:
            limit: Maximum number of messages to return

        Returns:
            List of recent messages
        """
        return self.message_history[-limit:]

    def clear_history(self) -> None:
        """Clear message history."""
        self.message_history = []

    def update_context(self, key: str, value: Any) -> None:
        """
        Update agent context.

        Args:
            key: Context key
            value: Context value

        Example:
            >>> agent.update_context("user_location", "Kampala")
            >>> agent.update_context("weather", {"temp": 25, "condition": "sunny"})
        """
        self.context[key] = value

    def get_context(self, key: str, default: Any = None) -> Any:
        """
        Get value from agent context.

        Args:
            key: Context key
            default: Default value if key not found

        Returns:
            Context value or default
        """
        return self.context.get(key, default)

    def __str__(self) -> str:
        """Human-readable agent representation."""
        return f"Agent[{self.agent_id}]: {self.role}"

    def __repr__(self) -> str:
        """Developer-friendly agent representation."""
        return (
            f"<{self.__class__.__name__} "
            f"id='{self.agent_id}' "
            f"tools={self.tools.list_tools()}>"
        )
