"""
ChromaDB Vector Store for EcoNavigator.

This module provides a wrapper around ChromaDB for storing and querying
embeddings. It handles:
- Creating/accessing collections
- Adding documents with embeddings
- Semantic search (finding similar documents)
- Persistence to disk

Key Concepts:
- Collection: A group of documents (e.g., "emission_factors", "user_memories")
- Document: Text + metadata stored with its embedding
- Query: Search for similar documents using embedding similarity

Example:
    >>> from src.core.vector_store import VectorStore
    >>>
    >>> # Initialize store
    >>> store = VectorStore()
    >>>
    >>> # Add documents
    >>> store.add_documents(
    ...     collection_name="emission_factors",
    ...     documents=["Cars emit 192g CO2/km", "Bikes emit 0g CO2/km"],
    ...     metadatas=[{"category": "transport"}, {"category": "transport"}]
    ... )
    >>>
    >>> # Query
    >>> results = store.query(
    ...     collection_name="emission_factors",
    ...     query_text="vehicle emissions",
    ...     n_results=2
    ... )
"""

from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
from pathlib import Path
from config.settings import CHROMA_PERSIST_DIRECTORY, CHROMA_COLLECTION_NAME
from src.rag.embeddings import embed_text, embed_documents
from src.utils.logger import get_logger

logger = get_logger(__name__)


class VectorStore:
    """
    Vector store using ChromaDB for embeddings storage and retrieval.

    Attributes:
        client: ChromaDB client instance
        persist_directory: Path where ChromaDB persists data
    """

    def __init__(self, persist_directory: Optional[str] = None):
        """
        Initialize ChromaDB vector store.

        Args:
            persist_directory: Path to persist ChromaDB data.
                Defaults to CHROMA_PERSIST_DIRECTORY from settings.

        Example:
            >>> store = VectorStore()  # Uses default from settings
            >>> # Or specify custom path:
            >>> store = VectorStore(persist_directory="./custom_db")
        """
        self.persist_directory = persist_directory or CHROMA_PERSIST_DIRECTORY

        # Create directory if it doesn't exist
        Path(self.persist_directory).mkdir(parents=True, exist_ok=True)

        # Initialize ChromaDB client with persistence
        self.client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=Settings(
                anonymized_telemetry=False,  # Disable telemetry
                allow_reset=True
            )
        )

        logger.info(
            f"VectorStore initialized",
            extra={"persist_directory": self.persist_directory}
        )

    def get_or_create_collection(
        self,
        collection_name: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> chromadb.Collection:
        """
        Get existing collection or create new one.

        Args:
            collection_name: Name of the collection
            metadata: Optional metadata for the collection

        Returns:
            ChromaDB collection instance

        Example:
            >>> collection = store.get_or_create_collection("emission_factors")
        """
        try:
            # Don't pass metadata if None/empty (ChromaDB doesn't like empty dict)
            if metadata:
                collection = self.client.get_or_create_collection(
                    name=collection_name,
                    metadata=metadata
                )
            else:
                collection = self.client.get_or_create_collection(
                    name=collection_name
                )

            logger.info(
                f"Collection accessed",
                extra={
                    "collection": collection_name,
                    "count": collection.count()
                }
            )

            return collection

        except Exception as e:
            logger.error(
                f"Failed to get/create collection: {str(e)}",
                extra={"collection": collection_name}
            )
            raise

    def add_documents(
        self,
        collection_name: str,
        documents: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        ids: Optional[List[str]] = None
    ) -> None:
        """
        Add documents to a collection with embeddings.

        Documents are automatically embedded using Gemini before storage.

        Args:
            collection_name: Name of the collection
            documents: List of document texts
            metadatas: Optional list of metadata dicts (one per document)
            ids: Optional list of unique IDs (auto-generated if not provided)

        Example:
            >>> store.add_documents(
            ...     collection_name="emission_factors",
            ...     documents=[
            ...         "Gasoline cars emit 192g CO2 per km",
            ...         "Electric cars emit 53g CO2 per km"
            ...     ],
            ...     metadatas=[
            ...         {"category": "transport", "mode": "car_gasoline"},
            ...         {"category": "transport", "mode": "car_electric"}
            ...     ],
            ...     ids=["car_gas", "car_elec"]
            ... )
        """
        collection = self.get_or_create_collection(collection_name)

        # Auto-generate IDs if not provided
        if ids is None:
            import uuid
            ids = [str(uuid.uuid4()) for _ in documents]

        # Embed all documents
        logger.info(
            f"Embedding {len(documents)} documents...",
            extra={"collection": collection_name}
        )
        embeddings = embed_documents(documents)

        # Add to ChromaDB
        collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas or [{} for _ in documents],
            ids=ids
        )

        logger.info(
            f"Added documents to collection",
            extra={
                "collection": collection_name,
                "count": len(documents),
                "total_in_collection": collection.count()
            }
        )

    def query(
        self,
        collection_name: str,
        query_text: str,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Query collection for similar documents.

        Uses semantic search to find documents similar to query_text.

        Args:
            collection_name: Name of the collection to search
            query_text: Query string
            n_results: Number of results to return (default: 5)
            where: Optional metadata filter (e.g., {"category": "transport"})

        Returns:
            Dict with 'documents', 'metadatas', 'distances', 'ids'

        Example:
            >>> # Find emission factors related to cars
            >>> results = store.query(
            ...     collection_name="emission_factors",
            ...     query_text="car emissions",
            ...     n_results=3,
            ...     where={"category": "transport"}
            ... )
            >>> for doc, meta, dist in zip(
            ...     results['documents'][0],
            ...     results['metadatas'][0],
            ...     results['distances'][0]
            ... ):
            ...     print(f"{doc} (similarity: {1-dist:.2f})")
        """
        collection = self.get_or_create_collection(collection_name)

        # Embed query
        query_embedding = embed_text(query_text, task_type="retrieval_query")

        # Query ChromaDB
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where
        )

        logger.info(
            f"Query executed",
            extra={
                "collection": collection_name,
                "query": query_text[:50],
                "n_results": n_results,
                "found": len(results['documents'][0]) if results['documents'] else 0
            }
        )

        return results

    def delete_collection(self, collection_name: str) -> None:
        """
        Delete a collection.

        Args:
            collection_name: Name of collection to delete

        Example:
            >>> store.delete_collection("old_data")
        """
        self.client.delete_collection(name=collection_name)
        logger.info(f"Collection deleted", extra={"collection": collection_name})

    def list_collections(self) -> List[str]:
        """
        List all collections in the vector store.

        Returns:
            List of collection names

        Example:
            >>> collections = store.list_collections()
            >>> print(collections)
            ['emission_factors', 'user_memories']
        """
        collections = self.client.list_collections()
        return [c.name for c in collections]

    def get_collection_count(self, collection_name: str) -> int:
        """
        Get number of documents in a collection.

        Args:
            collection_name: Collection name

        Returns:
            Number of documents

        Example:
            >>> count = store.get_collection_count("emission_factors")
            >>> print(f"Collection has {count} documents")
        """
        collection = self.get_or_create_collection(collection_name)
        return collection.count()

    def reset(self) -> None:
        """
        Reset the entire vector store (delete all collections).

        WARNING: This deletes all data!

        Example:
            >>> store.reset()  # Use with caution!
        """
        self.client.reset()
        logger.warning("VectorStore reset - all collections deleted")
