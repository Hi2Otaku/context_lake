"""Embedding model singleton client for semantic search."""

from __future__ import annotations

import logging

from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class EmbeddingClient:
    """Singleton-style embedding model manager.

    All methods are classmethods -- no instantiation needed.
    Follows the same pattern as Neo4jClient.
    """

    _model: SentenceTransformer | None = None

    @classmethod
    def load(cls, model_name: str = "all-MiniLM-L6-v2") -> None:
        """Load the sentence-transformer model into memory."""
        cls._model = SentenceTransformer(model_name)
        logger.info("Embedding model loaded: %s", model_name)

    @classmethod
    def unload(cls) -> None:
        """Unload the model and free memory."""
        cls._model = None

    @classmethod
    def is_loaded(cls) -> bool:
        """Return True if the model is loaded."""
        return cls._model is not None

    @classmethod
    def encode(cls, text: str) -> list[float]:
        """Encode text into a normalized embedding vector.

        Args:
            text: The input text to encode.

        Returns:
            A list of floats representing the embedding vector.

        Raises:
            RuntimeError: If the model has not been loaded.
        """
        if cls._model is None:
            raise RuntimeError("Embedding model not loaded")
        return cls._model.encode(text, normalize_embeddings=True).tolist()
