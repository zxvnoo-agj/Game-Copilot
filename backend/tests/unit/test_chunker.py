import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from utils.chunker import chunk_text


class TestChunker:
    """Tests for text chunking utility"""

    def test_chunk_short_text(self):
        """Test that short text is not split"""
        text = "短文本"
        chunks = chunk_text(text, chunk_size=100)
        assert len(chunks) == 1
        assert chunks[0] == text

    def test_chunk_long_text(self):
        """Test that long text is split"""
        text = "这是一段很长的文本。" * 50
        chunks = chunk_text(text, chunk_size=50, overlap=10)
        assert len(chunks) > 1

    def test_chunk_overlap(self):
        """Test overlap between chunks"""
        text = "第一句话。第二句话。第三句话。第四句话。"
        chunks = chunk_text(text, chunk_size=20, overlap=5)
        if len(chunks) > 1:
            # Check that consecutive chunks share some content
            assert any(
                chunks[i][-5:] in chunks[i + 1]
                for i in range(len(chunks) - 1)
            )
