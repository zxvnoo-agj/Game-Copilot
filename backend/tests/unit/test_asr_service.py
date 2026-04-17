"""
Unit tests for asr_service.py
Tests ASRService with mocked Vosk model
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
import os
import json

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from services.asr_service import ASRService, ASRServiceError


class TestASRService:
    """Test suite for ASRService"""

    def test_is_model_loaded_initialized(self):
        """Test is_model_loaded returns True when initialized"""
        # Create a mock service with initialized state
        service = ASRService.__new__(ASRService)
        service._initialized = True
        service._model = Mock()
        service._recognizer = Mock()

        assert service.is_model_loaded() is True

    def test_is_model_loaded_not_initialized(self):
        """Test is_model_loaded returns False when not initialized"""
        service = ASRService.__new__(ASRService)
        service._initialized = False
        service._model = None
        service._recognizer = None

        assert service.is_model_loaded() is False

    def test_is_model_loaded_no_model(self):
        """Test is_model_loaded returns False when model is None"""
        service = ASRService.__new__(ASRService)
        service._initialized = True
        service._model = None
        service._recognizer = Mock()

        assert service.is_model_loaded() is False

    def test_is_model_loaded_no_recognizer(self):
        """Test is_model_loaded returns False when recognizer is None"""
        service = ASRService.__new__(ASRService)
        service._initialized = True
        service._model = Mock()
        service._recognizer = None

        assert service.is_model_loaded() is False

    def test_start_streaming_not_initialized(self):
        """Test streaming start fails when not initialized"""
        service = ASRService.__new__(ASRService)
        service._initialized = False

        with pytest.raises(ASRServiceError) as exc_info:
            service.start_streaming()

        assert "not initialized" in str(exc_info.value).lower()

    def test_transcribe_streaming_not_initialized(self):
        """Test transcription fails when not initialized"""
        service = ASRService.__new__(ASRService)
        service._initialized = False

        with pytest.raises(ASRServiceError) as exc_info:
            list(service.transcribe_streaming())

        assert (
            "not initialized" in str(exc_info.value).lower()
            or "not started" in str(exc_info.value).lower()
        )

    def test_transcribe_streaming_no_stream(self):
        """Test transcription fails when stream not started"""
        service = ASRService.__new__(ASRService)
        service._initialized = True
        service._audio_stream = None

        with pytest.raises(ASRServiceError) as exc_info:
            list(service.transcribe_streaming())

        assert "not started" in str(exc_info.value).lower()

    def test_stop_streaming_no_stream(self):
        """Test stop streaming when no stream active"""
        service = ASRService.__new__(ASRService)
        service._audio_stream = None
        service._audio = None

        # Should not raise error
        service.stop_streaming()


class TestASRServiceError:
    """Test ASRServiceError exception"""

    def test_error_message(self):
        """Test error message"""
        error = ASRServiceError("Test error message")
        assert str(error) == "Test error message"

    def test_error_with_cause(self):
        """Test error with cause"""
        original_error = Exception("Original error")
        error = ASRServiceError("Test error")
        error.__cause__ = original_error
        assert str(error) == "Test error"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
