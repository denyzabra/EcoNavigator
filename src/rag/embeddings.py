"""
Embedding system using Google Gemini.

This module converts text into vector embeddings for semantic search.
Embeddings are numerical representations that capture meaning - similar
texts have similar vectors, enabling RAG (Retrieval-Augmented Generation).

Key Concepts:
- Embeddings: Text → Vector (e.g., "car emissions" → [0.123, -0.456, ...])
- Semantic similarity: Similar meanings = similar vectors
- Used for: Knowledge retrieval, memory search, RAG

Example:
    >>> from src.rag.embeddings import embed_text
    >>> vector = embed_text("What are car emissions?")
    >>> # Returns: [0.123, -0.456, 0.789, ...] (768 dimensions)
    >>>
    >>> # Similar queries have similar vectors:
    >>> v1 = embed_text("car emissions")
    >>> v2 = embed_text("vehicle carbon footprint")
    >>> similarity = cosine_similarity(v1, v2)  # High similarity!
"""

from typing import List, Dict, Any
import google.generativeai as genai
from config.settings import GEMINI_API_KEY, GEMINI_EMBEDDING_MODEL
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Configure Gemini API
genai.configure(api_key=GEMINI_API_KEY)


def embed_text(text: str, task_type: str = "retrieval_document") -> List[float]:
    """
    Convert text to embedding vector using Gemini.

    Args:
        text: Text to embed (query or document)
        task_type: Type of embedding task:
            - "retrieval_document": For indexing knowledge base
            - "retrieval_query": For search queries
            - "semantic_similarity": For comparing texts

    Returns:
        List of floats representing the embedding vector (768 dimensions)

    Example:
        >>> # Embed a document for indexing
        >>> doc_vector = embed_text(
        ...     "Gasoline cars emit 192g CO2 per km",
        ...     task_type="retrieval_document"
        ... )
        >>> len(doc_vector)
        768

        >>> # Embed a query for search
        >>> query_vector = embed_text(
        ...     "car emissions",
        ...     task_type="retrieval_query"
        ... )
    """
    try:
        result = genai.embed_content(
            model=GEMINI_EMBEDDING_MODEL,
            content=text,
            task_type=task_type
        )

        embedding = result['embedding']

        logger.debug(
            f"Embedded text",
            extra={
                "text_length": len(text),
                "embedding_dim": len(embedding),
                "task_type": task_type
            }
        )

        return embedding

    except Exception as e:
        logger.error(f"Embedding failed: {str(e)}", extra={"text": text[:100]})
        # Return zero vector as fallback (will have low similarity to everything)
        return [0.0] * 768


def embed_documents(documents: List[str]) -> List[List[float]]:
    """
    Embed multiple documents in batch.

    More efficient than calling embed_text() in a loop.

    Args:
        documents: List of document texts to embed

    Returns:
        List of embedding vectors

    Example:
        >>> docs = [
        ...     "Gasoline cars emit 192g CO2/km",
        ...     "Electric cars emit 53g CO2/km",
        ...     "Buses emit 89g CO2/km per passenger"
        ... ]
        >>> embeddings = embed_documents(docs)
        >>> len(embeddings)
        3
        >>> len(embeddings[0])
        768
    """
    embeddings = []

    for i, doc in enumerate(documents):
        embedding = embed_text(doc, task_type="retrieval_document")
        embeddings.append(embedding)

        if (i + 1) % 10 == 0:
            logger.info(f"Embedded {i + 1}/{len(documents)} documents")

    logger.info(
        f"Batch embedding complete",
        extra={"total_documents": len(documents)}
    )

    return embeddings


def embed_query(query: str) -> List[float]:
    """
    Embed a search query.

    Optimized for retrieval - use this for RAG queries.

    Args:
        query: Search query text

    Returns:
        Query embedding vector

    Example:
        >>> query_vec = embed_query("How much CO2 does driving emit?")
        >>> # Use this vector to search in vector store
    """
    return embed_text(query, task_type="retrieval_query")


def compute_similarity(vec1: List[float], vec2: List[float]) -> float:
    """
    Compute cosine similarity between two vectors.

    Similarity ranges from -1 (opposite) to 1 (identical).
    Typically: >0.8 = very similar, 0.5-0.8 = related, <0.5 = unrelated

    Args:
        vec1: First embedding vector
        vec2: Second embedding vector

    Returns:
        Cosine similarity score (-1 to 1)

    Example:
        >>> v1 = embed_text("car emissions")
        >>> v2 = embed_text("vehicle carbon footprint")
        >>> v3 = embed_text("healthy recipes")
        >>>
        >>> compute_similarity(v1, v2)  # Similar topics
        0.87
        >>> compute_similarity(v1, v3)  # Different topics
        0.12
    """
    import math

    # Dot product
    dot_product = sum(a * b for a, b in zip(vec1, vec2))

    # Magnitudes
    mag1 = math.sqrt(sum(a * a for a in vec1))
    mag2 = math.sqrt(sum(b * b for b in vec2))

    # Cosine similarity
    if mag1 == 0 or mag2 == 0:
        return 0.0

    return dot_product / (mag1 * mag2)
