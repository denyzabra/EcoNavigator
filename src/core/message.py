"""
Agent-to-Agent (A2A) Message Protocol

This module implements the structured messaging system that allows agents
to communicate with each other. Messages follow a standardized JSON format
with typed fields for sender, receiver, intent, and content.

Key Concepts:
- Intent: Defines the purpose of the message (request, inform, propose, etc.)
- Content: Flexible payload containing task-specific data
- Metadata: Additional context (timestamps, conversation threads, etc.)

Example:
    >>> msg = Message(
    ...     sender="CoordinatorAgent",
    ...     receiver="CommuteAgent",
    ...     intent=MessageIntent.REQUEST,
    ...     content={"task": "plan_commute", "location": "Kampala"}
    ... )
    >>> print(msg.to_json())
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field
import uuid


class MessageIntent(str, Enum):
    """
    Message intent types following FIPA-ACL standard.

    These performatives define what the sender wants the receiver to do:
    - REQUEST: Ask agent to perform a task
    - INFORM: Share information/results
    - PROPOSE: Suggest an action or solution
    - CONFIRM: Acknowledge or agree
    - REJECT: Decline a request/proposal
    - QUERY: Ask for information
    """
    REQUEST = "request"      # "Please calculate emissions for this route"
    INFORM = "inform"        # "Here are the results: CO2 = 5kg"
    PROPOSE = "propose"      # "I suggest taking the bus instead"
    CONFIRM = "confirm"      # "Acknowledged, task completed"
    REJECT = "reject"        # "Cannot fulfill this request"
    QUERY = "query"          # "What's the weather forecast?"


class Message(BaseModel):
    """
    Standard A2A message format for inter-agent communication.

    Attributes:
        sender: ID of the sending agent
        receiver: ID of the receiving agent (or "broadcast" for all)
        intent: The message intent/performative
        content: Flexible JSON payload with task data
        timestamp: ISO 8601 timestamp of message creation
        message_id: Unique identifier for this message
        thread_id: Conversation thread identifier (for multi-turn dialogues)
        metadata: Additional context (priority, timeout, etc.)

    Example:
        >>> # Coordinator asks CommuteAgent to plan a route
        >>> msg = Message(
        ...     sender="Coordinator",
        ...     receiver="CommuteAgent",
        ...     intent=MessageIntent.REQUEST,
        ...     content={
        ...         "task": "plan_commute",
        ...         "origin": {"lat": 0.3476, "lon": 32.5825},
        ...         "destination": {"lat": 0.3154, "lon": 32.5656},
        ...         "date": "2025-12-02"
        ...     }
        ... )

        >>> # CommuteAgent responds with results
        >>> response = Message(
        ...     sender="CommuteAgent",
        ...     receiver="Coordinator",
        ...     intent=MessageIntent.INFORM,
        ...     content={
        ...         "options": [
        ...             {"mode": "bus", "co2_kg": 1.2, "duration_min": 45},
        ...             {"mode": "bicycle", "co2_kg": 0.0, "duration_min": 60}
        ...         ],
        ...         "recommendation": "bus"
        ...     },
        ...     thread_id=msg.message_id  # Link to original request
        ... )
    """

    sender: str = Field(..., description="Sender agent ID")
    receiver: str = Field(..., description="Receiver agent ID or 'broadcast'")
    intent: MessageIntent = Field(..., description="Message intent/performative")
    content: Dict[str, Any] = Field(default_factory=dict, description="Message payload")
    timestamp: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="ISO 8601 timestamp"
    )
    message_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique message identifier"
    )
    thread_id: Optional[str] = Field(
        default=None,
        description="Conversation thread ID (for linking related messages)"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata (priority, timeout, etc.)"
    )

    def to_json(self) -> Dict[str, Any]:
        """Convert message to JSON-serializable dictionary."""
        return self.model_dump()

    @classmethod
    def from_json(cls, data: Dict[str, Any]) -> "Message":
        """Create message from JSON dictionary."""
        return cls(**data)

    def create_reply(
        self,
        intent: MessageIntent,
        content: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> "Message":
        """
        Create a reply message to this message.

        Automatically sets:
        - sender/receiver (swapped)
        - thread_id (links to original message)

        Args:
            intent: Intent of the reply
            content: Reply content
            metadata: Optional additional metadata

        Returns:
            New Message object linked to this conversation
        """
        return Message(
            sender=self.receiver,
            receiver=self.sender,
            intent=intent,
            content=content,
            thread_id=self.message_id,  # Link to original message
            metadata=metadata or {}
        )

    def __str__(self) -> str:
        """Human-readable message representation."""
        return (
            f"Message[{self.intent.value}]: {self.sender} → {self.receiver} | "
            f"Content: {str(self.content)[:50]}..."
        )
