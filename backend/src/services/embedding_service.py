import logging
import os

import numpy as np

logger = logging.getLogger(__name__)

# Default model - can be overridden by environment variable
DEFAULT_MODEL = "paraphrase-multilingual-MiniLM-L6-v2"
MODEL_PATH = os.environ.get("SENTENCE_TRANSFORMERS_MODEL", DEFAULT_MODEL)


class EmbeddingService:
    """Service for generating text embeddings using sentence-transformers"""

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or MODEL_PATH
        self._model = None
        self._embedding_dims = 384
        self._cache: dict[str, np.ndarray] = {}

    def _load_model(self):
        """Lazy load the embedding model"""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(self.model_name)
                logger.info(f"Loaded embedding model: {self.model_name}")
            except ImportError:
                logger.error(
                    "sentence-transformers not installed. "
                    "Install with: pip install sentence-transformers"
                )
                raise
            except Exception as e:
                logger.error(f"Failed to load embedding model: {e}")
                raise
        return self._model

    async def encode_text(self, text: str) -> np.ndarray:
        """Generate embedding for text with caching.

        Args:
            text: Input text

        Returns:
            384-dimensional float32 numpy array
        """
        # Check cache
        cache_key = text[:100]  # Use first 100 chars as cache key
        if cache_key in self._cache:
            return self._cache[cache_key]

        model = self._load_model()
        embedding = model.encode(text, convert_to_numpy=True)
        result = embedding.astype(np.float32)

        # Store in cache (limit cache size)
        if len(self._cache) < 1000:
            self._cache[cache_key] = result

        return result

    async def encode_batch(self, texts: list[str]) -> list[np.ndarray]:
        """Batch encode multiple texts.

        Args:
            texts: List of input texts

        Returns:
            List of embedding arrays
        """
        model = self._load_model()
        embeddings = model.encode(texts, convert_to_numpy=True)
        return [emb.astype(np.float32) for emb in embeddings]

    def is_available(self) -> bool:
        """Check if embedding model is available"""
        try:
            self._load_model()
            return True
        except Exception:
            return False

    def get_embedding_dims(self) -> int:
        """Get embedding dimensions"""
        return self._embedding_dims


# Singleton instance
_embedding_service: EmbeddingService | None = None


def get_embedding_service() -> EmbeddingService:
    """Get or create embedding service singleton"""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
