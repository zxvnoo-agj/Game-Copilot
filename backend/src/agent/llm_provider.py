from typing import Optional, Literal
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

ProviderType = Literal["openai", "anthropic", "deepseek", "dashscope", "ollama"]


class LLMProviderError(Exception):
    """Base exception for LLM provider errors"""

    pass


class LLMProvider(BaseModel):
    """LLM provider configuration"""

    provider: ProviderType = "openai"
    api_key: Optional[str] = "sk-630594b8e86a4663b87a7a8d63be68dc"
    model: str = "gpt-4o"
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 2000


class LLMWrapper:
    """LangChain 1.0 LLM wrapper with init_chat_model"""

    def __init__(self):
        self._llm = None
        self._config: Optional[LLMProvider] = None

    def configure(self, config: LLMProvider) -> None:
        """Configure the LLM provider using LangChain 1.0 init_chat_model"""
        self._config = config

        from langchain.chat_models import init_chat_model

        if config.provider == "openai":
            self._llm = init_chat_model(
                config.model,
                model_provider="openai",
                api_key=config.api_key,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
                base_url=config.base_url,
            )
        elif config.provider == "anthropic":
            self._llm = init_chat_model(
                config.model,
                model_provider="anthropic",
                api_key=config.api_key,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
            )
        elif config.provider == "deepseek":
            self._llm = init_chat_model(
                "deepseek-chat",
                model_provider="openai",
                api_key=config.api_key,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
                base_url=config.base_url or "https://api.deepseek.com/v1",
            )
        elif config.provider == "dashscope":
            # 阿里云百炼平台 - OpenAI 兼容模式
            self._llm = init_chat_model(
                config.model or "glm-5",
                model_provider="openai",
                api_key=config.api_key,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
                base_url=config.base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1",
            )
        elif config.provider == "ollama":
            self._llm = init_chat_model(
                config.model or "llama2",
                model_provider="ollama",
                base_url=config.base_url or "http://localhost:11434",
                temperature=config.temperature,
            )
        else:
            raise ValueError(f"Unknown provider: {config.provider}")

        logger.info(f"LLM configured: {config.provider}/{config.model}")

    def is_configured(self) -> bool:
        """Check if LLM is properly configured with valid API key"""
        if self._config is None or self._llm is None:
            return False

        # Check if API key is set (for providers that require it)
        if self._config.provider in ["openai", "anthropic", "deepseek"]:
            if not self._config.api_key:
                return False

        return True

    @property
    def llm(self):
        """Get the configured LLM instance"""
        if self._llm is None:
            raise RuntimeError("LLM not configured. Call configure() first.")
        return self._llm

    async def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate a response from the LLM"""
        if self._llm is None:
            raise LLMProviderError("LLM not configured")

        from langchain.messages import SystemMessage, HumanMessage

        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))

        messages.append(HumanMessage(content=prompt))

        try:
            response = await self._llm.ainvoke(messages)
            return str(response.content)
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            raise LLMProviderError(f"LLM generation failed: {e}") from e


def get_llm_wrapper() -> LLMWrapper:
    """Get the LLM wrapper instance"""
    return LLMWrapper()
