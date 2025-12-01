"""
Session Memory - Short-term Conversation Context

Manages conversation history for a single session.
Keeps recent messages, summarizes old ones to stay within token limits.

Example:
    >>> from src.memory.session_memory import SessionMemory
    >>> memory = SessionMemory(session_id="user123")
    >>>
    >>> # Add messages
    >>> memory.add_message("user", "How can I reduce emissions?")
    >>> memory.add_message("assistant", "Here are 3 ways...")
    >>>
    >>> # Get recent context
    >>> context = memory.get_context(limit=10)
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from config.settings import SESSION_MEMORY_MAX_MESSAGES
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SessionMemory:
    """
    Manages short-term conversation memory for a session.

    Keeps recent messages and conversation state.
    Auto-summarizes when history gets too long.

    Attributes:
        session_id: Unique session identifier
        messages: List of conversation messages
        max_messages: Maximum messages to keep in full detail
    """

    def __init__(
        self,
        session_id: str,
        max_messages: int = SESSION_MEMORY_MAX_MESSAGES
    ):
        """
        Initialize session memory.

        Args:
            session_id: Unique identifier for this session
            max_messages: Max messages to keep (default from settings)
        """
        self.session_id = session_id
        self.max_messages = max_messages
        self.messages: List[Dict[str, Any]] = []
        self.metadata: Dict[str, Any] = {
            "created_at": datetime.utcnow().isoformat(),
            "last_activity": datetime.utcnow().isoformat()
        }

        logger.info(
            f"Session memory initialized",
            extra={"session_id": session_id, "max_messages": max_messages}
        )

    def add_message(
        self,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Add message to conversation history.

        Args:
            role: Message role ("user", "assistant", "system")
            content: Message content
            metadata: Optional metadata (agent_id, intent, etc.)

        Example:
            >>> memory.add_message("user", "How much CO2 does driving emit?")
            >>> memory.add_message(
            ...     "assistant",
            ...     "Driving 10km emits ~1.92kg CO2",
            ...     metadata={"agent": "CommuteAgent"}
            ... )
        """
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata or {}
        }

        self.messages.append(message)
        self.metadata["last_activity"] = datetime.utcnow().isoformat()

        # Trim if too long
        if len(self.messages) > self.max_messages:
            self._trim_history()

        logger.debug(
            f"Message added",
            extra={
                "session_id": self.session_id,
                "role": role,
                "total_messages": len(self.messages)
            }
        )

    def get_recent_messages(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent messages.

        Args:
            limit: Number of recent messages to return

        Returns:
            List of recent messages

        Example:
            >>> recent = memory.get_recent_messages(limit=5)
            >>> for msg in recent:
            ...     print(f"{msg['role']}: {msg['content']}")
        """
        return self.messages[-limit:]

    def get_context(self, limit: int = 10) -> str:
        """
        Get conversation context as formatted string.

        Returns recent messages formatted for LLM prompt.

        Args:
            limit: Number of recent messages to include

        Returns:
            Formatted conversation context

        Example:
            >>> context = memory.get_context(limit=5)
            >>> print(context)
            '''
            User: How can I reduce emissions?
            Assistant: Here are 3 ways...
            User: What about diet?
            Assistant: Switching to plant-based...
            '''
        """
        recent = self.get_recent_messages(limit)

        if not recent:
            return ""

        formatted = []
        for msg in recent:
            role = msg["role"].capitalize()
            content = msg["content"]
            formatted.append(f"{role}: {content}")

        return "\n".join(formatted)

    def get_all_messages(self) -> List[Dict[str, Any]]:
        """Get all messages in this session."""
        return self.messages.copy()

    def clear(self) -> None:
        """Clear all messages from session."""
        self.messages = []
        logger.info(f"Session cleared", extra={"session_id": self.session_id})

    def _trim_history(self) -> None:
        """
        Trim message history when it exceeds max_messages.

        Keeps the most recent messages and optionally summarizes older ones.
        """
        # For now, simply keep the most recent messages
        # In production, you might summarize old messages with LLM
        old_count = len(self.messages)
        self.messages = self.messages[-self.max_messages:]

        logger.info(
            f"Session trimmed",
            extra={
                "session_id": self.session_id,
                "old_count": old_count,
                "new_count": len(self.messages)
            }
        )

    def get_stats(self) -> Dict[str, Any]:
        """
        Get session statistics.

        Returns:
            Dict with session stats

        Example:
            >>> stats = memory.get_stats()
            >>> print(stats)
            {
                'session_id': 'user123',
                'total_messages': 24,
                'created_at': '2025-12-01T10:00:00',
                'last_activity': '2025-12-01T10:15:00'
            }
        """
        return {
            "session_id": self.session_id,
            "total_messages": len(self.messages),
            **self.metadata
        }

    def __len__(self) -> int:
        """Return number of messages in session."""
        return len(self.messages)

    def __str__(self) -> str:
        """String representation of session."""
        return f"SessionMemory(id={self.session_id}, messages={len(self.messages)})"
