"""
Unit tests for llm_provider.py
Tests LLMWrapper with mocked LangChain
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from agent.llm_provider import LLMWrapper, LLMProvider, LLMProviderError


class TestLLMWrapper:
    """Test suite for LLMWrapper"""

    def test_is_configured_no_config(self):
        """Test is_configured returns False when no config"""
        wrapper = LLMWrapper()

        assert wrapper.is_configured() is False

    def test_is_configured_no_llm(self):
        """Test is_configured returns False when no LLM"""
        wrapper = LLMWrapper()
        wrapper._config = Mock()
        wrapper._config.provider = "openai"
        wrapper._config.api_key = "test-key"
        wrapper._llm = None

        assert wrapper.is_configured() is False

    def test_is_configured_openai_no_key(self):
        """Test is_configured returns False for OpenAI without API key"""
        wrapper = LLMWrapper()
        wrapper._config = Mock()
        wrapper._config.provider = "openai"
        wrapper._config.api_key = None
        wrapper._llm = Mock()

        assert wrapper.is_configured() is False

    def test_is_configured_openai_with_key(self):
        """Test is_configured returns True for OpenAI with API key"""
        wrapper = LLMWrapper()
        wrapper._config = Mock()
        wrapper._config.provider = "openai"
        wrapper._config.api_key = "test-key"
        wrapper._llm = Mock()

        assert wrapper.is_configured() is True

    def test_is_configured_ollama_no_key(self):
        """Test is_configured returns True for Ollama without API key"""
        wrapper = LLMWrapper()
        wrapper._config = Mock()
        wrapper._config.provider = "ollama"
        wrapper._config.api_key = None
        wrapper._llm = Mock()

        assert wrapper.is_configured() is True

    def test_is_configured_anthropic_no_key(self):
        """Test is_configured returns False for Anthropic without API key"""
        wrapper = LLMWrapper()
        wrapper._config = Mock()
        wrapper._config.provider = "anthropic"
        wrapper._config.api_key = None
        wrapper._llm = Mock()

        assert wrapper.is_configured() is False

    def test_is_configured_deepseek_no_key(self):
        """Test is_configured returns False for DeepSeek without API key"""
        wrapper = LLMWrapper()
        wrapper._config = Mock()
        wrapper._config.provider = "deepseek"
        wrapper._config.api_key = None
        wrapper._llm = Mock()

        assert wrapper.is_configured() is False

    def test_llm_property_not_configured(self):
        """Test llm property raises error when not configured"""
        wrapper = LLMWrapper()

        with pytest.raises(RuntimeError) as exc_info:
            _ = wrapper.llm

        assert "not configured" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_generate_not_configured(self):
        """Test generate raises error when not configured"""
        wrapper = LLMWrapper()

        with pytest.raises(LLMProviderError) as exc_info:
            await wrapper.generate("Hello")

        assert "not configured" in str(exc_info.value).lower()


class TestLLMProvider:
    """Test LLMProvider model"""

    def test_default_values(self):
        """Test default configuration values"""
        config = LLMProvider()

        assert config.provider == "openai"
        assert config.api_key is None
        assert config.model == "gpt-4o"
        assert config.base_url is None
        assert config.temperature == 0.7
        assert config.max_tokens == 2000

    def test_custom_values(self):
        """Test custom configuration values"""
        config = LLMProvider(
            provider="anthropic",
            api_key="custom-key",
            model="claude-3",
            base_url="https://custom.api.com",
            temperature=0.5,
            max_tokens=1000,
        )

        assert config.provider == "anthropic"
        assert config.api_key == "custom-key"
        assert config.model == "claude-3"
        assert config.base_url == "https://custom.api.com"
        assert config.temperature == 0.5
        assert config.max_tokens == 1000


class TestLLMProviderError:
    """Test LLMProviderError exception"""

    def test_error_message(self):
        """Test error message"""
        error = LLMProviderError("Test error message")
        assert str(error) == "Test error message"

    def test_error_with_cause(self):
        """Test error with cause"""
        original_error = Exception("Original error")
        error = LLMProviderError("Test error")
        error.__cause__ = original_error
        assert str(error) == "Test error"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
