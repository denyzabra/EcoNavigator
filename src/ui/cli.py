"""
CLI Interface for EcoNavigator

Simple command-line interface for interacting with the multi-agent system.
Provides conversational interaction with carbon footprint recommendations.

Usage:
    python -m src.ui.cli

Commands:
    - Type questions naturally (e.g., "How do I reduce my commute emissions?")
    - Use /clear to clear conversation history
    - Use /stats to see session statistics
    - Use /memory to view stored user preferences
    - Use /quit or /exit to quit

Example:
    >>> python -m src.ui.cli
    EcoNavigator: How can I help reduce your carbon footprint today?
    You: I drive 15km to work every day
    EcoNavigator: [agent responses with recommendations]
"""

import sys
import uuid
from typing import Optional
from datetime import datetime, UTC

from src.agents.coordinator import CoordinatorAgent
from src.memory.session_memory import SessionMemory
from src.memory.long_term_memory import LongTermMemory
from src.utils.logger import get_logger

logger = get_logger(__name__)


class EcoNavigatorCLI:
    """Command-line interface for EcoNavigator."""

    def __init__(self, user_id: Optional[str] = None):
        """
        Initialize CLI interface.

        Args:
            user_id: Optional user ID for memory persistence
        """
        self.user_id = user_id or f"cli_user_{uuid.uuid4().hex[:8]}"
        self.session_id = f"session_{uuid.uuid4().hex[:8]}"

        # Initialize components
        print("\n🔄 Initializing EcoNavigator...")
        try:
            self.coordinator = CoordinatorAgent()
            self.session_memory = SessionMemory(session_id=self.session_id)
            self.long_term_memory = LongTermMemory(user_id=self.user_id)
            print("✅ All systems ready!\n")
        except Exception as e:
            print(f"❌ Error initializing: {str(e)}")
            print("Please check your .env file and API keys.\n")
            sys.exit(1)

        # Welcome message
        self.welcome_shown = False

        logger.info(
            "CLI initialized",
            extra={
                "user_id": self.user_id,
                "session_id": self.session_id
            }
        )

    def show_welcome(self):
        """Display welcome message."""
        print("="*60)
        print("🌍 Welcome to EcoNavigator - Your Carbon Footprint Assistant")
        print("="*60)
        print("\nI'm here to help you reduce your environmental impact!")
        print("\nAvailable commands:")
        print("  /clear  - Clear conversation history")
        print("  /stats  - Show session statistics")
        print("  /memory - View your stored preferences")
        print("  /quit   - Exit EcoNavigator")
        print("\nJust ask me questions naturally, like:")
        print('  "How can I reduce my commute emissions?"')
        print('  "What\'s the carbon footprint of eating beef?"')
        print('  "Give me tips for saving energy at home"')
        print("\n" + "="*60 + "\n")

        self.welcome_shown = True

    def process_command(self, user_input: str) -> bool:
        """
        Process special commands.

        Args:
            user_input: User input string

        Returns:
            True if command was processed, False otherwise
        """
        command = user_input.strip().lower()

        if command in ["/quit", "/exit"]:
            self._handle_quit()
            return True

        elif command == "/clear":
            self._handle_clear()
            return True

        elif command == "/stats":
            self._handle_stats()
            return True

        elif command == "/memory":
            self._handle_memory()
            return True

        return False

    def _handle_quit(self):
        """Handle quit command."""
        stats = self.session_memory.get_stats()
        print(f"\n👋 Thanks for using EcoNavigator!")
        print(f"Session stats: {stats['message_count']} messages")
        print(f"Keep making sustainable choices! 🌱\n")
        sys.exit(0)

    def _handle_clear(self):
        """Handle clear command."""
        self.session_memory.clear()
        print("\n✅ Conversation history cleared.\n")

    def _handle_stats(self):
        """Handle stats command."""
        session_stats = self.session_memory.get_stats()
        memory_stats = self.long_term_memory.get_stats()

        print("\n" + "="*60)
        print("📊 Session Statistics")
        print("="*60)
        print(f"Session ID: {session_stats['session_id']}")
        print(f"Messages: {session_stats['message_count']}")
        print(f"User ID: {memory_stats['user_id']}")
        print(f"Stored Facts: {memory_stats['total_facts']}")
        print("="*60 + "\n")

    def _handle_memory(self):
        """Handle memory view command."""
        stats = self.long_term_memory.get_stats()

        print("\n" + "="*60)
        print("💾 Your Stored Preferences")
        print("="*60)
        print(f"User ID: {self.user_id}")
        print(f"Total facts: {stats['total_facts']}")

        # Try to get some recent facts
        context = self.long_term_memory.get_user_context("general preferences")
        if context != "No stored user context.":
            print(f"\n{context}")
        else:
            print("\nNo preferences stored yet.")

        print("="*60 + "\n")

    def chat(self):
        """Main chat loop."""
        if not self.welcome_shown:
            self.show_welcome()

        while True:
            try:
                # Get user input
                user_input = input("You: ").strip()

                if not user_input:
                    continue

                # Check for commands
                if self.process_command(user_input):
                    continue

                # Add to session memory
                self.session_memory.add_message(
                    role="user",
                    content=user_input
                )

                # Get context
                session_context = self.session_memory.get_context(limit=5)
                user_context = self.long_term_memory.get_user_context(user_input)

                # Build context dict
                context = {
                    "user_id": self.user_id,
                    "session_context": session_context,
                    "user_context": user_context,
                    "location": None  # Could extract from user input
                }

                # Process query through coordinator
                print("\n🤔 Thinking...\n")

                response = self.coordinator.process_user_query(
                    query=user_input,
                    context=context
                )

                # Extract response text
                if "summary" in response:
                    assistant_response = response["summary"]
                elif "error" in response:
                    assistant_response = f"Sorry, I encountered an error: {response['error']}"
                else:
                    assistant_response = "I'm not sure how to help with that. Can you rephrase?"

                # Add to session memory
                self.session_memory.add_message(
                    role="assistant",
                    content=assistant_response
                )

                # Display response
                print("EcoNavigator:", assistant_response)
                print()

                # Extract and store any user preferences from the conversation
                self._extract_preferences(user_input, response)

            except KeyboardInterrupt:
                print("\n")
                self._handle_quit()

            except Exception as e:
                logger.error(f"Error in chat loop: {str(e)}")
                print(f"\n❌ Error: {str(e)}")
                print("Please try again.\n")

    def _extract_preferences(self, user_input: str, response: dict):
        """
        Extract and store user preferences from conversation.

        This is a simple implementation. In production, you'd use
        NLP or LLM-based extraction.

        Args:
            user_input: User's message
            response: Coordinator's response
        """
        # Simple keyword-based extraction
        # In production, use LLM to extract structured preferences

        lower_input = user_input.lower()

        # Transport preferences
        if "drive" in lower_input or "car" in lower_input:
            self.long_term_memory.store_fact(
                f"User mentioned driving/car usage on {datetime.now(UTC).date()}",
                category="commute"
            )

        if "bike" in lower_input or "bicycle" in lower_input or "cycling" in lower_input:
            self.long_term_memory.store_fact(
                "User is interested in cycling",
                category="commute"
            )

        # Dietary preferences
        if any(word in lower_input for word in ["vegetarian", "vegan", "plant-based"]):
            self.long_term_memory.store_fact(
                "User prefers plant-based diet",
                category="diet"
            )

        if "meat" in lower_input or "beef" in lower_input:
            self.long_term_memory.store_fact(
                f"User asked about meat/beef on {datetime.now(UTC).date()}",
                category="diet"
            )


def main():
    """Main entry point for CLI."""
    # Optional: Accept user_id as command line argument
    user_id = None
    if len(sys.argv) > 1:
        user_id = sys.argv[1]

    cli = EcoNavigatorCLI(user_id=user_id)
    cli.chat()


if __name__ == "__main__":
    main()
