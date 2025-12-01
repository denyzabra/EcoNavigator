"""
Long-Term Memory - Persistent User Preferences

Stores user facts, preferences, and context across sessions using vector DB.
Enables personalization and remembering user details.

Example:
    >>> from src.memory.long_term_memory import LongTermMemory
    >>> memory = LongTermMemory(user_id="user123")
    >>>
    >>> # Store user facts
    >>> memory.store_fact("User lives in Kampala")
    >>> memory.store_fact("User prefers cycling to work")
    >>> memory.store_fact("User is vegetarian")
    >>>
    >>> # Retrieve relevant facts
    >>> facts = memory.retrieve_facts("commuting preferences")
    >>> # Returns: ["User prefers cycling to work"]
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from src.core.vector_store import VectorStore
from src.utils.logger import get_logger
from config.settings import LONG_TERM_MEMORY_TOP_K

logger = get_logger(__name__)


class LongTermMemory:
    """
    Manages long-term user memory using vector store.

    Stores facts, preferences, and context that persist across sessions.
    Uses semantic search to retrieve relevant memories.

    Attributes:
        user_id: Unique user identifier
        vector_store: ChromaDB vector store
        collection_name: Collection for this user's memories
    """

    def __init__(self, user_id: str):
        """
        Initialize long-term memory for a user.

        Args:
            user_id: Unique identifier for the user

        Example:
            >>> memory = LongTermMemory(user_id="user123")
        """
        self.user_id = user_id
        self.vector_store = VectorStore()
        self.collection_name = f"user_memory_{user_id}"

        logger.info(
            f"Long-term memory initialized",
            extra={"user_id": user_id, "collection": self.collection_name}
        )

    def store_fact(
        self,
        fact: str,
        category: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Store a fact about the user.

        Facts are embedded and stored in vector DB for semantic retrieval.

        Args:
            fact: Factual statement about user
            category: Optional category (preferences, habits, goals)
            metadata: Optional additional metadata

        Example:
            >>> memory.store_fact(
            ...     "User commutes 15km to work daily",
            ...     category="commute"
            ... )
            >>> memory.store_fact(
            ...     "User prefers plant-based diet",
            ...     category="diet"
            ... )
        """
        # Prepare metadata
        fact_metadata = {
            "user_id": self.user_id,
            "category": category or "general",
            "stored_at": datetime.utcnow().isoformat(),
            **(metadata or {})
        }

        # Store in vector DB
        self.vector_store.add_documents(
            collection_name=self.collection_name,
            documents=[fact],
            metadatas=[fact_metadata],
            ids=[f"{self.user_id}_{datetime.utcnow().timestamp()}"]
        )

        logger.info(
            f"Fact stored",
            extra={
                "user_id": self.user_id,
                "category": category,
                "fact_length": len(fact)
            }
        )

    def retrieve_facts(
        self,
        query: str,
        top_k: int = LONG_TERM_MEMORY_TOP_K,
        category: Optional[str] = None
    ) -> List[str]:
        """
        Retrieve relevant facts using semantic search.

        Args:
            query: Query to find relevant facts
            top_k: Number of facts to retrieve
            category: Optional filter by category

        Returns:
            List of relevant facts

        Example:
            >>> # Get commute-related facts
            >>> facts = memory.retrieve_facts(
            ...     "How does user commute?",
            ...     category="commute"
            ... )
            >>> print(facts)
            ['User commutes 15km to work daily', 'User prefers cycling']
        """
        try:
            # Build filter
            where_filter = {"user_id": self.user_id}
            if category:
                where_filter["category"] = category

            # Query vector store
            results = self.vector_store.query(
                collection_name=self.collection_name,
                query_text=query,
                n_results=top_k,
                where=where_filter
            )

            # Extract facts
            if results['documents'] and results['documents'][0]:
                facts = results['documents'][0]
                logger.info(
                    f"Facts retrieved",
                    extra={
                        "user_id": self.user_id,
                        "query": query[:30],
                        "results": len(facts)
                    }
                )
                return facts
            else:
                logger.info(f"No facts found for query", extra={"query": query[:30]})
                return []

        except Exception as e:
            logger.error(f"Failed to retrieve facts: {str(e)}")
            return []

    def get_all_facts(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get all stored facts for this user.

        Args:
            category: Optional filter by category

        Returns:
            List of fact dictionaries with metadata

        Example:
            >>> all_facts = memory.get_all_facts()
            >>> diet_facts = memory.get_all_facts(category="diet")
        """
        # Note: ChromaDB doesn't have a simple "get all" for a collection
        # This is a simplified implementation
        # In production, you'd maintain a separate index

        logger.info(
            f"Retrieving all facts",
            extra={"user_id": self.user_id, "category": category}
        )

        # For now, return empty list
        # Full implementation would query ChromaDB with appropriate filters
        return []

    def update_preference(
        self,
        preference_key: str,
        preference_value: Any
    ) -> None:
        """
        Update a user preference.

        Stored as a fact with special category "preference".

        Args:
            preference_key: Preference name
            preference_value: Preference value

        Example:
            >>> memory.update_preference("transport_mode", "bicycle")
            >>> memory.update_preference("diet_type", "vegetarian")
            >>> memory.update_preference("home_region", "US")
        """
        fact = f"User preference: {preference_key} = {preference_value}"

        self.store_fact(
            fact=fact,
            category="preference",
            metadata={
                "preference_key": preference_key,
                "preference_value": str(preference_value)
            }
        )

        logger.info(
            f"Preference updated",
            extra={
                "user_id": self.user_id,
                "key": preference_key,
                "value": preference_value
            }
        )

    def get_user_context(self, query: Optional[str] = None) -> str:
        """
        Get formatted user context for LLM prompts.

        Args:
            query: Optional query to find relevant context

        Returns:
            Formatted string with user facts

        Example:
            >>> context = memory.get_user_context("commute advice")
            >>> print(context)
            '''
            User context:
            - User commutes 15km to work daily
            - User prefers cycling to work
            - User lives in Kampala
            '''
        """
        if query:
            facts = self.retrieve_facts(query, top_k=5)
        else:
            # Get general facts (would need proper implementation)
            facts = []

        if not facts:
            return "No stored user context."

        formatted = "User context:\n"
        for fact in facts:
            formatted += f"- {fact}\n"

        return formatted.strip()

    def clear_memory(self) -> None:
        """
        Clear all memories for this user.

        WARNING: This permanently deletes user data!

        Example:
            >>> memory.clear_memory()  # Use with caution!
        """
        try:
            self.vector_store.delete_collection(self.collection_name)
            logger.warning(
                f"User memory cleared",
                extra={"user_id": self.user_id}
            )
        except Exception as e:
            logger.error(f"Failed to clear memory: {str(e)}")

    def get_stats(self) -> Dict[str, Any]:
        """
        Get memory statistics.

        Returns:
            Dict with memory stats

        Example:
            >>> stats = memory.get_stats()
            >>> print(stats)
            {'user_id': 'user123', 'total_facts': 15}
        """
        try:
            count = self.vector_store.get_collection_count(self.collection_name)
            return {
                "user_id": self.user_id,
                "total_facts": count,
                "collection": self.collection_name
            }
        except:
            return {
                "user_id": self.user_id,
                "total_facts": 0,
                "collection": self.collection_name
            }

    def __str__(self) -> str:
        """String representation of memory."""
        stats = self.get_stats()
        return f"LongTermMemory(user={self.user_id}, facts={stats.get('total_facts', 0)})"
