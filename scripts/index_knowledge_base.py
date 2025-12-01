"""
Index Emission Factors into Vector Store

This script indexes the emission factors from config/emission_factors.json
into ChromaDB for RAG (Retrieval-Augmented Generation).

Run this ONCE after setup to populate the knowledge base.

Usage:
    python scripts/index_knowledge_base.py

What it does:
1. Loads emission factors from JSON
2. Embeds each factor using Gemini
3. Stores in ChromaDB vector store
4. Enables semantic search for agents

After running, agents can use retrieve_knowledge() to get factual data.
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.rag.retrieval import index_emission_factors, get_retrieval_stats
from src.utils.logger import get_logger

logger = get_logger(__name__)


def main():
    """Index emission factors into vector store."""
    print("=" * 60)
    print("EcoNavigator - Knowledge Base Indexing")
    print("=" * 60)
    print()

    try:
        # Index emission factors
        print("📚 Loading emission factors from config/emission_factors.json...")
        count = index_emission_factors()

        print(f"✅ Successfully indexed {count} emission factors!")
        print()

        # Show stats
        print("📊 Vector Store Statistics:")
        stats = get_retrieval_stats()
        for key, value in stats.items():
            print(f"   {key}: {value}")

        print()
        print("=" * 60)
        print("✅ Knowledge base ready for RAG!")
        print("=" * 60)
        print()
        print("Agents can now use retrieve_knowledge() to:")
        print("  - Get factual emission data")
        print("  - Ground responses in real science")
        print("  - Prevent hallucinations")
        print()

    except Exception as e:
        print(f"❌ Error indexing knowledge base: {str(e)}")
        logger.error(f"Indexing failed: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
