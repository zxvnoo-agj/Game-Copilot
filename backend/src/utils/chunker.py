import logging
import re

logger = logging.getLogger(__name__)


def chunk_text(text: str, chunk_size: int = 350, overlap: int = 60) -> list[str]:
    """Split Chinese text into chunks with overlap.

    Args:
        text: Input text to chunk
        chunk_size: Target chunk size in characters (default: 350)
        overlap: Overlap between chunks in characters (default: 60)

    Returns:
        List of text chunks
    """
    if not text or len(text) <= chunk_size:
        return [text] if text else []

    chunks = []
    start = 0

    while start < len(text):
        # Find end position
        end = start + chunk_size

        if end >= len(text):
            # Last chunk - take remaining text
            chunks.append(text[start:])
            break

        # Try to split on sentence boundary
        segment = text[start:end]
        sentence_boundaries = [m.start() for m in re.finditer(r'[。！？\n]', segment)]

        if sentence_boundaries:
            # Split at last sentence boundary
            end = start + sentence_boundaries[-1] + 1
        else:
            # No sentence boundary found, try comma
            comma_positions = [m.start() for m in re.finditer(r'[，,]', segment)]
            if comma_positions:
                end = start + comma_positions[-1] + 1
            else:
                # Force split at chunk_size
                end = start + chunk_size

        chunks.append(text[start:end])

        # Move start forward with overlap
        start = end - overlap if end - overlap > start else end

    return chunks
