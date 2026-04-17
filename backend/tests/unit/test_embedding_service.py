import pytest
import numpy as np
from services.embedding_service import EmbeddingService


class TestEmbeddingService:
    """Tests for EmbeddingService"""

    @pytest.fixture
    def embedding_service(self):
        return EmbeddingService()

    @pytest.mark.asyncio
    async def test_encode_text(self, embedding_service):
        """Test text encoding"""
        if not embedding_service.is_available():
            pytest.skip("Embedding model not available")

        embedding = await embedding_service.encode_text("测试文本")
        assert isinstance(embedding, np.ndarray)
        assert embedding.shape == (384,)
        assert embedding.dtype == np.float32

    def test_is_available(self, embedding_service):
        """Test availability check"""
        # Should not raise
        result = embedding_service.is_available()
        assert isinstance(result, bool)
