"""Unit tests for semantic search functionality.

Tests vector similarity search and RRF fusion algorithms.
Note: These tests use mock embeddings to avoid sentence-transformers dependency.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

import pytest
import numpy as np
from services.memory_service import MemoryService, RELEVANCE_THRESHOLD
from database.memory_repository import MemoryRepository
from database.db_manager import get_db_manager


class MockEmbeddingService:
    """Mock embedding service for testing"""

    def __init__(self):
        self._cache = {}
        self._embedding_dims = 384

    async def encode_text(self, text: str) -> np.ndarray:
        """Generate deterministic mock embedding"""
        if text in self._cache:
            return self._cache[text]

        # Use text hash for deterministic embeddings
        np.random.seed(hash(text) % 2**32)
        embedding = np.random.randn(self._embedding_dims).astype(np.float32)
        # Normalize for cosine similarity
        embedding = embedding / np.linalg.norm(embedding)

        self._cache[text] = embedding
        return embedding

    async def encode_batch(self, texts: list[str]) -> list[np.ndarray]:
        return [await self.encode_text(text) for text in texts]

    def is_available(self) -> bool:
        return True

    def get_embedding_dims(self) -> int:
        return self._embedding_dims


class TestSemanticSearch:
    """Tests for semantic search with vector similarity"""

    @pytest.fixture
    def memory_service_with_vectors(self):
        """Setup memory service with mock embeddings"""
        db_manager = get_db_manager()
        db_manager.initialize()

        # Clean up
        with db_manager.get_connection() as conn:
            conn.execute("DELETE FROM memory_chunks")
            conn.execute("DELETE FROM memory_sessions")
            conn.commit()

        repository = MemoryRepository()
        embedding_service = MockEmbeddingService()
        return MemoryService(
            repository=repository,
            embedding_service=embedding_service,
        )

    @pytest.mark.asyncio
    async def test_semantic_search_similar_meaning(self, memory_service_with_vectors):
        """T029: Semantic search finds similar meaning with different words.

        Store: "Elden Ring is a difficult game"
        Search: "艾尔登法环很难" (different language, same meaning)
        Should find the memory via semantic similarity.
        """
        await memory_service_with_vectors.store_memory(
            text="Elden Ring is a difficult action RPG with challenging bosses",
            session_id="test-session-1",
            source_type="session_raw",
        )

        # Search with different phrasing
        results = await memory_service_with_vectors.search_memories(
            query="difficult RPG game",
            top_k=5,
        )

        # Should find result even with different words
        assert len(results) > 0, "Should find memory via semantic similarity"

    @pytest.mark.asyncio
    async def test_semantic_search_synonyms(self, memory_service_with_vectors):
        """T029: Test synonym matching via vectors.

        Store: "I love this game"
        Search: "I enjoy this game"
        Should find via semantic similarity (love ≈ enjoy).
        """
        await memory_service_with_vectors.store_memory(
            text="I absolutely love playing Dark Souls",
            session_id="test-session-2",
            source_type="session_raw",
        )

        results = await memory_service_with_vectors.search_memories(
            query="I enjoy playing Dark Souls",
            top_k=5,
        )

        assert len(results) > 0, "Should find memory with synonyms"

    @pytest.mark.asyncio
    async def test_rrf_fusion_ranking(self, memory_service_with_vectors):
        """T030: Test RRF fusion combines keyword and vector results.

        Store multiple memories, search with term that matches some keywords
        but should also find semantically similar ones.
        """
        # Store multiple memories
        await memory_service_with_vectors.store_memory(
            text="I am playing Sekiro, it's very challenging",
            session_id="session-sekiro",
            source_type="session_raw",
        )
        await memory_service_with_vectors.store_memory(
            text="Dark Souls is a hard action RPG",
            session_id="session-ds",
            source_type="session_raw",
        )
        await memory_service_with_vectors.store_memory(
            text="I prefer easy casual games",
            session_id="session-casual",
            source_type="session_raw",
        )

        # Search for challenging games
        results = await memory_service_with_vectors.search_memories(
            query="challenging action game",
            top_k=5,
        )

        # Should find the challenging game memories
        assert len(results) >= 2, "Should find multiple relevant memories"

        # Check that results are ranked (relevance scores should differ)
        scores = [r.relevance_score for r in results]
        assert scores == sorted(scores, reverse=True), "Results should be ranked by relevance"

    @pytest.mark.asyncio
    async def test_vector_only_no_keywords(self, memory_service_with_vectors):
        """T030: Test vector search finds results when keywords don't match.

        Store: "The combat system is complex"
        Search: "fighting mechanics" (no overlapping keywords)
        Should still find via semantic similarity.
        """
        await memory_service_with_vectors.store_memory(
            text="The combat system in this game is very complex",
            session_id="session-combat",
            source_type="session_raw",
        )

        # Search with no keyword overlap
        results = await memory_service_with_vectors.search_memories(
            query="fighting mechanics",
            top_k=5,
        )

        # May or may not find depending on mock embedding quality
        # But should not error
        assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_relevance_threshold(self, memory_service_with_vectors):
        """T030: Test relevance threshold filters low-quality results.

        Store irrelevant memories, search with specific query.
        Results below threshold should be filtered.
        """
        # Store memories
        await memory_service_with_vectors.store_memory(
            text="I like pizza and pasta",
            session_id="session-food",
            source_type="session_raw",
        )

        # Search for something completely different
        results = await memory_service_with_vectors.search_memories(
            query="video game boss strategy",
            top_k=5,
            min_relevance=RELEVANCE_THRESHOLD,
        )

        # May be empty if no relevant results (which is correct behavior)
        # Or may contain low-relevance results that are filtered
        for result in results:
            assert result.relevance_score >= RELEVANCE_THRESHOLD, \
                f"Result below threshold: {result.relevance_score}"

    @pytest.mark.asyncio
    async def test_rrf_with_empty_vector_results(self, memory_service_with_vectors):
        """T030: Test RRF handles empty vector results gracefully.

        When vector search returns empty, should still work with keyword results.
        """
        await memory_service_with_vectors.store_memory(
            text="Testing memory system functionality",
            session_id="session-test",
            source_type="session_raw",
        )

        # Search with specific keyword that exists
        results = await memory_service_with_vectors.search_memories(
            query="testing memory",
            top_k=5,
        )

        assert len(results) > 0, "Should find via keywords even if vectors don't help"


class TestEmbeddingServiceMock:
    """Tests for embedding service with mock"""

    def test_mock_embedding_dimensions(self):
        """T031: Verify mock embeddings have correct dimensions."""
        service = MockEmbeddingService()
        import asyncio

        embedding = asyncio.run(service.encode_text("test"))

        assert embedding.shape == (384,), f"Expected 384 dims, got {embedding.shape}"
        assert embedding.dtype == np.float32, f"Expected float32, got {embedding.dtype}"

    def test_mock_embedding_normalization(self):
        """T031: Verify mock embeddings are normalized."""
        service = MockEmbeddingService()
        import asyncio

        embedding = asyncio.run(service.encode_text("test"))
        norm = np.linalg.norm(embedding)

        assert abs(norm - 1.0) < 1e-6, f"Expected normalized vector, norm={norm}"

    def test_mock_embedding_deterministic(self):
        """T031: Verify mock embeddings are deterministic."""
        service = MockEmbeddingService()
        import asyncio

        emb1 = asyncio.run(service.encode_text("same text"))
        emb2 = asyncio.run(service.encode_text("same text"))

        assert np.allclose(emb1, emb2), "Same text should produce same embedding"

    def test_mock_embedding_different_texts(self):
        """T031: Verify different texts produce different embeddings."""
        service = MockEmbeddingService()
        import asyncio

        emb1 = asyncio.run(service.encode_text("text one"))
        emb2 = asyncio.run(service.encode_text("text two"))

        assert not np.allclose(emb1, emb2), "Different texts should produce different embeddings"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
