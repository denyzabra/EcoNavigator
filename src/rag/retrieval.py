"""
RAG (Retrieval-Augmented Generation) retrieval system.

This module provides high-level functions for knowledge retrieval
that agents can use to ground their responses in factual data.

Key Concepts:
- RAG: Retrieve relevant knowledge, then generate response
- Grounding: Use retrieved facts to prevent hallucinations
- Semantic search: Find relevant info even if wording differs

Example:
    >>> from src.rag.retrieval import retrieve_knowledge
    >>>
    >>> # Agent wants to answer "Are cars or buses better?"
    >>> context = retrieve_knowledge(
    ...     query="car vs bus emissions",
    ...     collection="emission_factors",
    ...     top_k=3
    ... )
    >>> # Returns: ["Cars emit 192g CO2/km", "Buses emit 89g CO2/km", ...]
    >>>
    >>> # Agent uses context in LLM prompt:
    >>> response = llm.generate(
    ...     prompt=f"Context: {context}\n\nQuestion: Are cars or buses better?",
    ... )
"""

from typing import List, Dict, Any, Optional
import json
from pathlib import Path
from config.settings import CHROMA_COLLECTION_NAME, KNOWLEDGE_BASE_DIR
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Global vector store instance
_vector_store = None


def get_vector_store():
    """
    Get or create global VectorStore instance.

    Returns:
        VectorStore instance

    Example:
        >>> store = get_vector_store()
    """
    global _vector_store
    if _vector_store is None:
        # Lazy import to avoid circular dependency
        from src.core.vector_store import VectorStore
        _vector_store = VectorStore()
    return _vector_store


def retrieve_knowledge(
    query: str,
    collection: str = CHROMA_COLLECTION_NAME,
    top_k: int = 5,
    filter: Optional[Dict[str, Any]] = None
) -> str:
    """
    Retrieve relevant knowledge for a query.

    This is the main RAG function agents should use.

    Args:
        query: Search query (e.g., "car emissions", "beef carbon footprint")
        collection: Collection to search (default: emission_factors)
        top_k: Number of results to retrieve
        filter: Optional metadata filter (e.g., {"category": "transport"})

    Returns:
        Formatted string with retrieved knowledge

    Example:
        >>> # Agent processing user query about commuting
        >>> context = retrieve_knowledge(
        ...     query="commute emissions different transport modes",
        ...     top_k=3
        ... )
        >>> print(context)
        '''
        1. Gasoline cars emit 192g CO2 per km on average
        2. Buses emit 89g CO2 per km per passenger
        3. Bicycles emit 0g CO2 (zero direct emissions)
        '''

        >>> # Use in agent prompt:
        >>> prompt = f'''
        ... You are CommuteAgent. Use this factual data:
        ...
        ... {context}
        ...
        ... User question: What's the greenest way to commute 10km?
        ... '''
    """
    store = get_vector_store()

    try:
        results = store.query(
            collection_name=collection,
            query_text=query,
            n_results=top_k,
            where=filter
        )

        # Format results as numbered list
        if not results['documents'] or not results['documents'][0]:
            logger.warning(
                f"No results found for query",
                extra={"query": query, "collection": collection}
            )
            return "No relevant knowledge found."

        documents = results['documents'][0]
        metadatas = results['metadatas'][0]

        formatted_results = []
        for i, (doc, meta) in enumerate(zip(documents, metadatas), 1):
            # Include metadata context if available
            meta_str = ""
            if meta.get('category'):
                meta_str = f"[{meta['category']}] "

            formatted_results.append(f"{i}. {meta_str}{doc}")

        context = "\n".join(formatted_results)

        logger.info(
            f"Retrieved knowledge",
            extra={
                "query": query[:50],
                "results_count": len(documents),
                "collection": collection
            }
        )

        return context

    except Exception as e:
        logger.error(
            f"Retrieval failed: {str(e)}",
            extra={"query": query, "collection": collection}
        )
        return "Error retrieving knowledge."


def retrieve_emission_factor(
    activity: str,
    category: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """
    Retrieve specific emission factor data.

    More precise than general retrieval - finds exact emission factors.

    Args:
        activity: Activity name (e.g., "car_gasoline", "beef", "solar")
        category: Optional category filter ("transport", "food", "energy")

    Returns:
        Emission factor dict or None if not found

    Example:
        >>> # Get car emissions
        >>> factor = retrieve_emission_factor("car_gasoline", category="transport")
        >>> print(factor)
        {
            'activity': 'car_gasoline',
            'co2_kg_per_km': 0.192,
            'description': 'Average gasoline car emissions',
            'category': 'transport'
        }

        >>> # Use in calculation
        >>> distance_km = 50
        >>> co2 = distance_km * factor['co2_kg_per_km']
        >>> print(f"Emissions: {co2} kg CO2")
    """
    store = get_vector_store()

    try:
        # Build query
        query = f"{activity} emissions"
        filter = {"category": category} if category else None

        results = store.query(
            collection_name=CHROMA_COLLECTION_NAME,
            query_text=query,
            n_results=1,
            where=filter
        )

        if results['documents'] and results['documents'][0]:
            metadata = results['metadatas'][0][0]
            return metadata

        return None

    except Exception as e:
        logger.error(
            f"Failed to retrieve emission factor: {str(e)}",
            extra={"activity": activity, "category": category}
        )
        return None


def index_emission_factors(emission_factors_path: Optional[Path] = None) -> int:
    """
    Index emission factors from JSON file into vector store.

    This creates the knowledge base that agents will query via RAG.

    Args:
        emission_factors_path: Path to emission_factors.json
            (defaults to config/emission_factors.json)

    Returns:
        Number of emission factors indexed

    Example:
        >>> # Run this once to populate the vector store
        >>> count = index_emission_factors()
        >>> print(f"Indexed {count} emission factors")

        >>> # Now agents can retrieve them:
        >>> context = retrieve_knowledge("car emissions")
    """
    if emission_factors_path is None:
        emission_factors_path = Path("config/emission_factors.json")

    logger.info(f"Loading emission factors from {emission_factors_path}")

    # Load emission factors JSON
    with open(emission_factors_path, 'r') as f:
        data = json.load(f)

    store = get_vector_store()
    documents = []
    metadatas = []
    ids = []

    # Process each category (transport, food, energy, etc.)
    for category, items in data.items():
        if category == "regional_grids":
            # Handle regional grids (nested structure)
            for region_code, region_data in items.items():
                doc_text = (
                    f"{region_data['name']} electricity grid emits "
                    f"{region_data['co2_kg_per_kwh']} kg CO2 per kWh"
                )
                documents.append(doc_text)
                metadatas.append({
                    "category": "energy",
                    "subcategory": "regional_grid",
                    "region": region_code,
                    **region_data
                })
                ids.append(f"grid_{region_code}")

        else:
            # Handle other categories (transport, food, energy, household)
            for item_name, item_data in items.items():
                if isinstance(item_data, dict) and not isinstance(list(item_data.values())[0], dict):
                    # Single emission factor (e.g., car_gasoline)
                    # Extract the emission value (could be co2_kg_per_km, co2_kg_per_kg, etc.)
                    emission_key = [k for k in item_data.keys() if k.startswith('co2_')][0]
                    emission_value = item_data[emission_key]
                    unit = emission_key.replace('co2_', '')

                    doc_text = (
                        f"{item_name.replace('_', ' ').title()}: "
                        f"{item_data.get('description', '')} - "
                        f"{emission_value} kg CO2 per {unit.replace('_', ' ')}"
                    )

                    documents.append(doc_text)
                    metadatas.append({
                        "category": category,
                        "item": item_name,
                        **item_data
                    })
                    ids.append(f"{category}_{item_name}")

                elif isinstance(item_data, dict):
                    # Nested structure (e.g., energy -> electricity -> grid_average)
                    for sub_item_name, sub_item_data in item_data.items():
                        if isinstance(sub_item_data, dict):
                            emission_key = [k for k in sub_item_data.keys() if k.startswith('co2_')][0]
                            emission_value = sub_item_data[emission_key]
                            unit = emission_key.replace('co2_', '')

                            doc_text = (
                                f"{item_name.replace('_', ' ').title()} - "
                                f"{sub_item_name.replace('_', ' ').title()}: "
                                f"{sub_item_data.get('description', '')} - "
                                f"{emission_value} kg CO2 per {unit.replace('_', ' ')}"
                            )

                            documents.append(doc_text)
                            metadatas.append({
                                "category": category,
                                "item": item_name,
                                "sub_item": sub_item_name,
                                **sub_item_data
                            })
                            ids.append(f"{category}_{item_name}_{sub_item_name}")

    # Add to vector store
    logger.info(f"Indexing {len(documents)} emission factors...")

    store.add_documents(
        collection_name=CHROMA_COLLECTION_NAME,
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )

    logger.info(
        f"Emission factors indexed successfully",
        extra={"total_indexed": len(documents)}
    )

    return len(documents)


def get_retrieval_stats(collection: str = CHROMA_COLLECTION_NAME) -> Dict[str, Any]:
    """
    Get statistics about indexed knowledge.

    Args:
        collection: Collection name

    Returns:
        Dict with stats (count, categories, etc.)

    Example:
        >>> stats = get_retrieval_stats()
        >>> print(stats)
        {
            'total_documents': 45,
            'collection': 'eco_navigator_knowledge',
            'categories': ['transport', 'food', 'energy']
        }
    """
    store = get_vector_store()

    try:
        count = store.get_collection_count(collection)

        return {
            'total_documents': count,
            'collection': collection,
            'status': 'ready' if count > 0 else 'empty'
        }

    except Exception as e:
        logger.error(f"Failed to get stats: {str(e)}")
        return {'status': 'error', 'error': str(e)}
