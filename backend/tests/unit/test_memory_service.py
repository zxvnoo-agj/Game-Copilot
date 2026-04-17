import pytest
from models.memory_chunk import MemoryChunk
from services.memory_service import MemoryService
from database.memory_repository import MemoryRepository


class TestMemoryService:
    """Tests for MemoryService"""

    @pytest.fixture
    def memory_service(self):
        repository = MemoryRepository()
        return MemoryService(repository=repository)

    @pytest.mark.asyncio
    async def test_store_memory(self, memory_service):
        """Test storing memory chunks"""
        chunks = await memory_service.store_memory(
            text="我喜欢玩ARPG游戏，特别是魂类游戏",
            session_id="test-session-1",
        )
        assert len(chunks) > 0
        assert chunks[0].chunk_text is not None

    @pytest.mark.asyncio
    async def test_search_memories_keyword(self, memory_service):
        """Test keyword search via FTS5"""
        # Store some memories
        await memory_service.store_memory(
            text="我在玩艾尔登法环，卡在恶兆妖鬼了",
            session_id="test-session-2",
        )

        # Search
        results = await memory_service.search_memories(
            query="艾尔登法环",
            top_k=5,
        )
        assert len(results) > 0

    @pytest.mark.asyncio
    async def test_get_session_memories(self, memory_service):
        """Test retrieving session memories"""
        session_id = "test-session-3"
        await memory_service.store_memory(
            text="测试会话内容",
            session_id=session_id,
        )

        memories = await memory_service.get_session_memories(session_id)
        assert len(memories) > 0
