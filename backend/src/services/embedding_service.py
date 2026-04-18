import logging
import os

import numpy as np

logger = logging.getLogger(__name__)

# Default embedding configuration
DEFAULT_EMBEDDING_MODEL = "text-embedding-v4"
DEFAULT_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"


class EmbeddingService:
    """Service for generating text embeddings via HTTP API (DashScope/BaiLian)"""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = DEFAULT_EMBEDDING_MODEL,
        base_url: str = DEFAULT_BASE_URL,
    ):
        self.api_key = api_key or os.environ.get("DASHSCOPE_API_KEY", "")
        self.model = model
        self.base_url = base_url.rstrip("/")
        self._embedding_dims = 1536  # text-embedding-v4 outputs 1536 dims
        self._cache: dict[str, np.ndarray] = {}

    def _get_api_key(self) -> str:
        """Get API key from settings if not provided directly"""
        if self.api_key:
            return self.api_key

        # Try to load from settings service
        try:
            from services.settings_service import get_settings_service

            settings_service = get_settings_service()
            settings = settings_service.get_settings()
            return settings.llm_api_key or ""
        except Exception:
            return ""

    async def _call_embedding_api(self, texts: list[str]) -> list[np.ndarray]:
        """Call DashScope embedding API via HTTP.

        Args:
            texts: List of texts to encode

        Returns:
            List of embedding arrays
        """
        import aiohttp

        api_key = self._get_api_key()
        if not api_key:
            raise RuntimeError("No API key configured for embedding service")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "input": {
                "texts": texts,
            },
        }

        url = f"{self.base_url}/embeddings"

        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload) as response:
                if response.status != 200:
                    text = await response.text()
                    raise RuntimeError(
                        f"Embedding API error: {response.status} - {text}"
                    )

                data = await response.json()

                if "error" in data:
                    raise RuntimeError(f"Embedding API error: {data['error']}")

                # Parse embeddings from response
                embeddings = []
                for item in data.get("embeddings", []):
                    vector = np.array(item["embedding"], dtype=np.float32)
                    embeddings.append(vector)

                return embeddings

    async def encode_text(self, text: str) -> np.ndarray:
        """Generate embedding for text with caching.

        Args:
            text: Input text

        Returns:
            1536-dimensional float32 numpy array
        """
        if not text:
            return np.zeros(self._embedding_dims, dtype=np.float32)

        # Check cache
        cache_key = text[:100]  # Use first 100 chars as cache key
        if cache_key in self._cache:
            return self._cache[cache_key]

        # Call API
        embeddings = await self._call_embedding_api([text])
        result = embeddings[0]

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
        if not texts:
            return []

        # Check cache first
        results = []
        uncached_texts = []
        uncached_indices = []

        for i, text in enumerate(texts):
            cache_key = text[:100] if text else ""
            if cache_key in self._cache:
                results.append(self._cache[cache_key])
            else:
                results.append(None)  # Placeholder
                uncached_texts.append(text)
                uncached_indices.append(i)

        # Call API for uncached texts
        if uncached_texts:
            embeddings = await self._call_embedding_api(uncached_texts)

            for idx, embedding in zip(uncached_indices, embeddings, strict=False):
                results[idx] = embedding

                # Cache result
                cache_key = texts[idx][:100] if texts[idx] else ""
                if cache_key and len(self._cache) < 1000:
                    self._cache[cache_key] = embedding

        return results

    def is_available(self) -> bool:
        """Check if embedding service is available (has API key)"""
        return bool(self._get_api_key())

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
