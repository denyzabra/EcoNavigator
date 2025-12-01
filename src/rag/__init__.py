"""RAG (Retrieval-Augmented Generation) system for EcoNavigator."""

from .embeddings import embed_text, embed_documents
from .retrieval import retrieve_knowledge, index_emission_factors

__all__ = [
    "embed_text",
    "embed_documents",
    "retrieve_knowledge",
    "index_emission_factors"
]
