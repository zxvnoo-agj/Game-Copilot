from pydantic import BaseModel, Field, validator
from typing import Optional
from pathlib import Path
from datetime import datetime
import sqlite3
import logging

from database.db_manager import get_db_manager

logger = logging.getLogger(__name__)


# Supported LLM providers
SUPPORTED_PROVIDERS = {"openai", "anthropic", "deepseek", "dashscope", "ollama"}

# Default models by provider
DEFAULT_MODELS = {
    "openai": "gpt-4o",
    "anthropic": "claude-3-opus-20240229",
    "deepseek": "deepseek-chat",
    "dashscope": "glm-5",
    "ollama": "llama2",
}


class UserSettings(BaseModel):
    """User configuration settings"""

    id: Optional[int] = None
    hotkey: str = "Ctrl+Shift+K"
    pet_appearance: str = "default"
    overlay_position: str = "bottom-right"
    overlay_opacity: float = Field(default=0.8, ge=0.0, le=1.0)
    click_through: bool = False
    audio_input_device: Optional[str] = None
    audio_output_device: Optional[str] = None
    language: str = "zh-CN"
    theme: str = "system"
    auto_start: bool = False
    llm_provider: str = "openai"
    llm_api_key: Optional[str] = None
    llm_model: str = "gpt-4o"
    vision_enabled: bool = False
    vision_api_key: Optional[str] = None
    secondary_monitor: bool = False
    asr_model: str = "vosk-model-small-cn"
    input_mode: str = Field(default="voice", pattern="^(voice|text)$")

    @validator("llm_provider")
    def validate_provider(cls, v):
        """Validate LLM provider is supported"""
        if v not in SUPPORTED_PROVIDERS:
            raise ValueError(
                f"Unsupported LLM provider: {v}. Must be one of: {SUPPORTED_PROVIDERS}"
            )
        return v

    @validator("llm_api_key")
    def validate_api_key(cls, v, values):
        """Validate API key format for providers that require it"""
        if v is None or v.strip() == "":
            return v

        provider = values.get("llm_provider", "openai")

        # Basic format validation for different providers
        if provider in ["openai", "anthropic"]:
            if not v.startswith("sk-"):
                raise ValueError(f"Invalid API key format for {provider}. Must start with 'sk-'")
        elif provider == "dashscope":
            if not v.startswith("sk-"):
                raise ValueError(f"Invalid API key format for DashScope. Must start with 'sk-'")

        return v

    @validator("llm_model")
    def validate_model(cls, v, values):
        """Validate model name is not empty"""
        if not v or v.strip() == "":
            provider = values.get("llm_provider", "openai")
            return DEFAULT_MODELS.get(provider, "gpt-4o")
        return v

    def get_masked_api_key(self) -> str:
        """Return API key masked for display (show only last 4 chars)"""
        if not self.llm_api_key:
            return ""
        if len(self.llm_api_key) <= 4:
            return "****"
        return "*" * (len(self.llm_api_key) - 4) + self.llm_api_key[-4:]

    class Config:
        from_attributes = True


class SettingsService:
    """Service for managing user settings"""

    _instance: Optional["SettingsService"] = None
    _current_settings: Optional[UserSettings] = None

    def __init__(self):
        self.db_manager = get_db_manager()

    def __new__(cls) -> "SettingsService":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def load_settings(self) -> UserSettings:
        """Load settings from database"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.execute("SELECT * FROM user_settings ORDER BY id DESC LIMIT 1")
                row = cursor.fetchone()

                if row:
                    self._current_settings = UserSettings(
                        id=row["id"],
                        hotkey=row["hotkey"],
                        pet_appearance=row["pet_appearance"],
                        overlay_position=row["overlay_position"],
                        overlay_opacity=row["overlay_opacity"],
                        click_through=bool(row["click_through"]),
                        audio_input_device=row["audio_input_device"],
                        audio_output_device=row["audio_output_device"],
                        language=row["language"],
                        theme=row["theme"],
                        auto_start=bool(row["auto_start"]),
                        llm_provider=row["llm_provider"],
                        llm_api_key=row["llm_api_key_encrypted"],
                        llm_model=row["llm_model"],
                        vision_enabled=bool(row["vision_enabled"]),
                        vision_api_key=row["vision_api_key_encrypted"],
                        secondary_monitor=bool(row["secondary_monitor"]),
                        asr_model=row["asr_model"],
                        input_mode=row["input_mode"] if "input_mode" in row.keys() else "voice",
                    )
                    logger.info("Settings loaded from database")
                else:
                    self._current_settings = UserSettings()
                    await self.save_settings()
                    logger.info("Created default settings")
        except Exception as e:
            logger.error(f"Failed to load settings: {e}")
            self._current_settings = UserSettings()

        return self._current_settings

    async def save_settings(self, settings: Optional[UserSettings] = None) -> None:
        """Save settings to database"""
        if settings:
            self._current_settings = settings

        if not self._current_settings:
            raise ValueError("No settings to save")

        now = int(datetime.now().timestamp())

        with self.db_manager.get_connection() as conn:
            if self._current_settings.id:
                conn.execute(
                    """
                    UPDATE user_settings SET
                        hotkey = ?, pet_appearance = ?, overlay_position = ?,
                        overlay_opacity = ?, click_through = ?, audio_input_device = ?,
                        audio_output_device = ?, language = ?, theme = ?,
                        auto_start = ?, llm_provider = ?, llm_api_key_encrypted = ?,
                        llm_model = ?, vision_enabled = ?, vision_api_key_encrypted = ?,
                        secondary_monitor = ?, asr_model = ?, input_mode = ?, updated_at = ?
                    WHERE id = ?
                """,
                    (
                        self._current_settings.hotkey,
                        self._current_settings.pet_appearance,
                        self._current_settings.overlay_position,
                        self._current_settings.overlay_opacity,
                        int(self._current_settings.click_through),
                        self._current_settings.audio_input_device,
                        self._current_settings.audio_output_device,
                        self._current_settings.language,
                        self._current_settings.theme,
                        int(self._current_settings.auto_start),
                        self._current_settings.llm_provider,
                        self._current_settings.llm_api_key,
                        self._current_settings.llm_model,
                        int(self._current_settings.vision_enabled),
                        self._current_settings.vision_api_key,
                        int(self._current_settings.secondary_monitor),
                        self._current_settings.asr_model,
                        self._current_settings.input_mode,
                        now,
                        self._current_settings.id,
                    ),
                )
            else:
                cursor = conn.execute(
                    """
                    INSERT INTO user_settings (
                        hotkey, pet_appearance, overlay_position, overlay_opacity,
                        click_through, audio_input_device, audio_output_device,
                        language, theme, auto_start, llm_provider, llm_api_key_encrypted,
                        llm_model, vision_enabled, vision_api_key_encrypted, secondary_monitor,
                        asr_model, input_mode, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        self._current_settings.hotkey,
                        self._current_settings.pet_appearance,
                        self._current_settings.overlay_position,
                        self._current_settings.overlay_opacity,
                        int(self._current_settings.click_through),
                        self._current_settings.audio_input_device,
                        self._current_settings.audio_output_device,
                        self._current_settings.language,
                        self._current_settings.theme,
                        int(self._current_settings.auto_start),
                        self._current_settings.llm_provider,
                        self._current_settings.llm_api_key,
                        self._current_settings.llm_model,
                        int(self._current_settings.vision_enabled),
                        self._current_settings.vision_api_key,
                        int(self._current_settings.secondary_monitor),
                        self._current_settings.asr_model,
                        self._current_settings.input_mode,
                        now,
                        now,
                    ),
                )
                self._current_settings.id = cursor.lastrowid

            conn.commit()

        logger.info("Settings saved to database")

    def get_settings(self) -> UserSettings:
        """Get current settings"""
        if not self._current_settings:
            raise RuntimeError("Settings not loaded. Call load_settings() first.")
        return self._current_settings

    async def update_setting(self, key: str, value) -> UserSettings:
        """Update a single setting"""
        if not self._current_settings:
            await self.load_settings()

        if not hasattr(self._current_settings, key):
            raise ValueError(f"Unknown setting: {key}")

        setattr(self._current_settings, key, value)
        await self.save_settings()

        return self._current_settings


def get_settings_service() -> SettingsService:
    """Get the singleton settings service instance"""
    return SettingsService()
