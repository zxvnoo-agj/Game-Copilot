"""
Unit tests for voice_session_service.py
Tests VoiceSessionService with mocked dependencies
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from services.voice_session_service import (
    VoiceSessionService,
    VoiceSessionError,
    ASRModelNotLoadedError,
    LLMAPIKeyMissingError,
    NetworkError,
)
from agent.llm_provider import LLMProviderError
from models.voice_session import VoiceSession


@pytest.fixture
def mock_asr_service():
    """Mock ASR service"""
    service = Mock()
    service.is_model_loaded.return_value = True
    service.start_streaming = Mock()
    service.stop_streaming = Mock()
    service.transcribe_streaming = Mock(return_value=iter(["Hello", "world"]))
    return service


@pytest.fixture
def mock_llm_wrapper():
    """Mock LLM wrapper"""
    wrapper = Mock()
    wrapper.is_configured.return_value = True
    wrapper._config = Mock()
    wrapper.configure = Mock()
    wrapper.generate = Mock(return_value=asyncio.Future())
    wrapper.generate.return_value.set_result("Test response")
    return wrapper


@pytest.fixture
def mock_mcp_toolkit():
    """Mock MCP toolkit"""
    return Mock()


@pytest.fixture
def voice_session_service(mock_asr_service, mock_llm_wrapper, mock_mcp_toolkit):
    """Create VoiceSessionService with mocked dependencies"""
    with (
        patch("services.voice_session_service.get_asr_service", return_value=mock_asr_service),
        patch("services.voice_session_service.get_llm_wrapper", return_value=mock_llm_wrapper),
        patch("services.voice_session_service.get_mcp_toolkit", return_value=mock_mcp_toolkit),
    ):
        service = VoiceSessionService()
        return service


class TestVoiceSessionService:
    """Test suite for VoiceSessionService"""

    @pytest.mark.asyncio
    async def test_start_session_success(self, voice_session_service):
        """Test successful session start"""
        session = await voice_session_service.start_session()

        assert session is not None
        assert session.id is not None
        assert session.status == "active"
        assert voice_session_service.current_session == session

    @pytest.mark.asyncio
    async def test_start_session_asr_not_loaded(self, voice_session_service, mock_asr_service):
        """Test session start fails when ASR model not loaded"""
        mock_asr_service.is_model_loaded.return_value = False

        with pytest.raises(ASRModelNotLoadedError) as exc_info:
            await voice_session_service.start_session()

        assert "ASR model is not loaded" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_start_session_already_active(self, voice_session_service):
        """Test starting session when one already exists"""
        # Start first session
        session1 = await voice_session_service.start_session()

        # Start second session - should complete first
        session2 = await voice_session_service.start_session()

        assert session1.status == "completed"
        assert session2.status == "active"

    @pytest.mark.asyncio
    async def test_capture_audio_success(self, voice_session_service):
        """Test successful audio capture"""
        await voice_session_service.start_session()

        transcription = await voice_session_service.capture_audio(duration=0.1)

        assert transcription == "Hello world"
        assert voice_session_service.current_session.transcription == "Hello world"

    @pytest.mark.asyncio
    async def test_capture_audio_no_session(self, voice_session_service):
        """Test capture audio fails without active session"""
        with pytest.raises(VoiceSessionError) as exc_info:
            await voice_session_service.capture_audio()

        assert "No active session" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_capture_audio_no_speech(self, voice_session_service, mock_asr_service):
        """Test capture audio when no speech detected"""
        await voice_session_service.start_session()

        # Mock empty transcription
        mock_asr_service.transcribe_streaming.return_value = iter([])

        with pytest.raises(VoiceSessionError) as exc_info:
            await voice_session_service.capture_audio(duration=0.1)

        assert "No speech detected" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_get_response_success(self, voice_session_service):
        """Test successful LLM response"""
        await voice_session_service.start_session()
        voice_session_service.current_session.transcription = "Hello"

        response = await voice_session_service.get_response()

        assert response == "Test response"
        assert voice_session_service.current_session.llm_response == "Test response"

    @pytest.mark.asyncio
    async def test_get_response_no_transcription(self, voice_session_service):
        """Test get response fails without transcription"""
        await voice_session_service.start_session()

        with pytest.raises(VoiceSessionError) as exc_info:
            await voice_session_service.get_response()

        assert "No transcription available" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_get_response_llm_not_configured(self, voice_session_service, mock_llm_wrapper):
        """Test get response fails when LLM not configured"""
        await voice_session_service.start_session()
        voice_session_service.current_session.transcription = "Hello"
        mock_llm_wrapper.is_configured.return_value = False

        with pytest.raises(LLMAPIKeyMissingError) as exc_info:
            await voice_session_service.get_response()

        assert "LLM API key is not configured" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_get_response_api_key_error(self, voice_session_service, mock_llm_wrapper):
        """Test get response with invalid API key"""
        await voice_session_service.start_session()
        voice_session_service.current_session.transcription = "Hello"

        # Mock API key error
        error_future = asyncio.Future()
        error_future.set_exception(Exception("Invalid API key"))
        mock_llm_wrapper.generate.return_value = error_future

        with pytest.raises(LLMAPIKeyMissingError) as exc_info:
            await voice_session_service.get_response()

        assert "api key" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_get_response_network_error_with_retry(
        self, voice_session_service, mock_llm_wrapper
    ):
        """Test get response retries on network error"""
        await voice_session_service.start_session()
        voice_session_service.current_session.transcription = "Hello"

        # Mock network error (always fail with LLMProviderError containing timeout)
        call_count = 0

        async def mock_generate(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            raise LLMProviderError("Connection timeout")

        mock_llm_wrapper.generate.side_effect = mock_generate

        # Should fail after 3 retries
        with pytest.raises(NetworkError) as exc_info:
            await voice_session_service.get_response()

        assert "network" in str(exc_info.value).lower()
        assert call_count == 3  # Should attempt 3 times

    @pytest.mark.asyncio
    async def test_complete_session_success(self, voice_session_service):
        """Test successful session completion"""
        await voice_session_service.start_session()
        session = await voice_session_service.complete_session()

        assert session.status == "completed"
        assert voice_session_service.current_session is None

    @pytest.mark.asyncio
    async def test_fail_session(self, voice_session_service):
        """Test session failure"""
        await voice_session_service.start_session()
        session = await voice_session_service.fail_session("Test error")

        assert session.status == "failed"
        assert voice_session_service.current_session is None

    def test_get_current_session(self, voice_session_service):
        """Test getting current session"""
        # Initially None
        assert voice_session_service.get_current_session() is None

        # After starting session (need to run async)
        async def start():
            return await voice_session_service.start_session()

        session = asyncio.run(start())
        assert voice_session_service.get_current_session() == session


class TestVoiceSessionErrorHandling:
    """Test error handling scenarios"""

    def test_asr_model_not_loaded_error(self):
        """Test ASRModelNotLoadedError exception"""
        error = ASRModelNotLoadedError("Test error")
        assert isinstance(error, VoiceSessionError)
        assert str(error) == "Test error"

    def test_llm_api_key_missing_error(self):
        """Test LLMAPIKeyMissingError exception"""
        error = LLMAPIKeyMissingError("Test error")
        assert isinstance(error, VoiceSessionError)
        assert str(error) == "Test error"

    def test_network_error(self):
        """Test NetworkError exception"""
        error = NetworkError("Test error")
        assert isinstance(error, VoiceSessionError)
        assert str(error) == "Test error"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
