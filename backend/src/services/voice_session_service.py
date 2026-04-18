import asyncio
import logging
import traceback
from datetime import datetime
from pathlib import Path

from agent.llm_provider import LLMProvider, LLMProviderError, get_llm_wrapper
from mcp.mcp_toolkit import get_mcp_toolkit
from models.voice_session import VoiceSession
from services.asr_service import ASRServiceError, get_asr_service
from services.diary_service import get_diary_service
from services.settings_service import get_settings_service

logger = logging.getLogger(__name__)


class VoiceSessionError(Exception):
    """Base exception for voice session errors"""

    pass


class ASRModelNotLoadedError(VoiceSessionError):
    """Raised when ASR model is not loaded"""

    pass


class LLMAPIKeyMissingError(VoiceSessionError):
    """Raised when LLM API key is not configured"""

    pass


class NetworkError(VoiceSessionError):
    """Raised when network connection fails"""

    pass


class AudioCaptureError(VoiceSessionError):
    """Raised when audio capture fails"""

    pass


class TranscriptionError(VoiceSessionError):
    """Raised when transcription fails"""

    pass


class VoiceSessionService:
    """Service for managing voice sessions with enhanced error handling"""

    def __init__(self):
        self.asr_service = get_asr_service()
        self.llm_wrapper = get_llm_wrapper()
        self.mcp_toolkit = get_mcp_toolkit()
        self.current_session: VoiceSession | None = None
        self.audio_dir = Path("backend/data/audio")
        self.audio_dir.mkdir(parents=True, exist_ok=True)
        self._error_counts = {"asr": 0, "llm": 0, "network": 0, "audio": 0}
        self._last_error_time: datetime | None = None
        self._text_mode_only = False  # Flag for text-only mode when ASR unavailable

    def _check_asr_available(self) -> bool:
        """Check if ASR service is available with detailed logging"""
        try:
            available = self.asr_service.is_model_loaded()
            if not available:
                logger.error("ASR model is not loaded. Please check:")
                logger.error("  1. Vosk model files are in backend/data/vosk-model")
                logger.error("  2. Model initialization completed successfully")
            else:
                logger.debug("ASR model is loaded and ready")
            return available
        except Exception as e:
            logger.error(f"ASR availability check failed: {e}")
            logger.debug(f"ASR check traceback: {traceback.format_exc()}")
            return False

    def _check_llm_configured(self) -> bool:
        """Check if LLM is configured with valid API key from settings"""
        try:
            settings_service = get_settings_service()
            settings = settings_service.get_settings()

            if not settings.llm_provider:
                logger.error("LLM provider not configured")
                return False

            if not settings.llm_model:
                logger.error(f"LLM model not configured for provider: {settings.llm_provider}")
                return False

            # For providers that require API key (not ollama)
            if settings.llm_provider != "ollama":
                if not settings.llm_api_key:
                    logger.error(f"API key not configured for provider: {settings.llm_provider}")
                    return False

                # Validate API key format
                if not self._validate_api_key_format(settings.llm_provider, settings.llm_api_key):
                    logger.error(f"Invalid API key format for provider: {settings.llm_provider}")
                    return False

            logger.debug(f"LLM configured: {settings.llm_provider} / {settings.llm_model}")
            return True
        except Exception as e:
            logger.error(f"LLM configuration check failed: {e}")
            logger.debug(f"LLM check traceback: {traceback.format_exc()}")
            return False

    def _validate_api_key_format(self, provider: str, api_key: str) -> bool:
        """Validate API key format for different providers"""
        if provider in ["openai", "anthropic", "deepseek", "dashscope"]:
            # Most providers use sk- prefix
            if not api_key.startswith("sk-"):
                logger.warning(f"API key for {provider} should start with 'sk-'")
                return False
        return True

    def _record_error(self, error_type: str):
        """Record error occurrence for monitoring"""
        self._error_counts[error_type] = self._error_counts.get(error_type, 0) + 1
        self._last_error_time = datetime.now()

        # Log error statistics
        total_errors = sum(self._error_counts.values())
        logger.warning(f"Error statistics: {self._error_counts} (total: {total_errors})")

    def _should_retry(self, error_type: str) -> bool:
        """Determine if operation should be retried based on recent errors"""
        if self._last_error_time is None:
            return True

        # If too many recent errors, don't retry
        if self._error_counts.get(error_type, 0) > 3:
            time_since_last_error = (datetime.now() - self._last_error_time).seconds
            if time_since_last_error < 60:  # Wait 60s after 3 errors
                logger.warning(f"Too many {error_type} errors, skipping retry")
                return False

        return True

    async def start_session(self, text_mode: bool = False) -> VoiceSession:
        """Start a new voice session with pre-flight checks

        Args:
            text_mode: If True, skip ASR check and use text-only mode
        """
        logger.info("Starting new voice session...")

        # Check if there's already an active session
        if self.current_session:
            logger.warning(f"Session already in progress: {self.current_session.id}")
            logger.info("Completing previous session before starting new one")
            try:
                await self.complete_session()
            except Exception as e:
                logger.error(f"Failed to complete previous session: {e}")
                await self._force_cleanup()

        # Check ASR availability - fall back to text-only mode if unavailable
        if not self._check_asr_available():
            if text_mode:
                logger.info("ASR unavailable, operating in text-only mode")
                self._text_mode_only = True
            else:
                self._record_error("asr")
                # Instead of raising error, fall back to text mode
                logger.warning("ASR unavailable, enabling text-only mode")
                self._text_mode_only = True

        # Check LLM configuration
        if not self._check_llm_configured():
            logger.error(
                "LLM not configured. Please configure LLM settings via the settings dialog."
            )
            raise LLMAPIKeyMissingError(
                "LLM is not configured. Please add your API key and model in settings."
            )

        try:
            self.current_session = VoiceSession()
            logger.info(f"Voice session started: {self.current_session.id}")
            return self.current_session
        except Exception as e:
            logger.error(f"Failed to create voice session: {e}")
            logger.debug(f"Session creation traceback: {traceback.format_exc()}")
            raise VoiceSessionError(f"Failed to start session: {e}") from e

    async def _force_cleanup(self):
        """Force cleanup of current session in case of error"""
        logger.warning("Forcing session cleanup")
        try:
            if self.current_session:
                self.current_session.fail("Forced cleanup due to error")
                self.current_session = None
        except Exception as e:
            logger.error(f"Error during force cleanup: {e}")
        finally:
            # Reset error counts after cleanup
            self._error_counts = dict.fromkeys(self._error_counts, 0)

    async def capture_audio(self, duration: float = 5.0) -> str:
        """Capture audio from microphone with enhanced error handling"""
        if not self.current_session:
            raise VoiceSessionError("No active session. Please start a session first.")

        # Verify ASR is still available
        if not self._check_asr_available():
            self._record_error("asr")
            await self.fail_session("ASR model not available")
            raise ASRModelNotLoadedError(
                "ASR model is not loaded. Please check the model installation."
            )

        audio_path = self.audio_dir / f"{self.current_session.id}.wav"
        self.current_session.audio_input = str(audio_path)

        logger.info(f"Capturing audio for {duration}s")
        transcription_parts = []

        try:
            self.asr_service.start_streaming()
            logger.debug("ASR streaming started")

            import time

            start_time = time.time()
            last_partial_time = start_time
            max_silence = 3  # Max 3 seconds of silence before stopping

            while time.time() - start_time < duration:
                try:
                    # Check for silence timeout
                    current_time = time.time()
                    if current_time - last_partial_time > max_silence:
                        logger.info(f"Silence detected for {max_silence}s, stopping capture")
                        break

                    for part in self.asr_service.transcribe_streaming():
                        if part:
                            transcription_parts.append(part)
                            last_partial_time = time.time()
                            logger.debug(f"Transcription partial: {part}")
                            break

                except ASRServiceError as e:
                    self._record_error("asr")
                    logger.error(f"ASR service error: {e}")
                    await self.fail_session(f"ASR error: {str(e)}")
                    raise TranscriptionError(f"ASR service failed: {str(e)}") from e
                except Exception as e:
                    logger.error(f"Unexpected ASR streaming error: {e}")
                    logger.debug(f"ASR traceback: {traceback.format_exc()}")
                    await self.fail_session(f"ASR streaming error: {str(e)}")
                    raise TranscriptionError(f"ASR streaming failed: {str(e)}") from e

            transcription = " ".join(transcription_parts).strip()

            if not transcription:
                logger.warning("No speech detected during audio capture")
                await self.fail_session("No speech detected")
                raise AudioCaptureError(
                    "No speech was detected. Please try speaking louder or check your microphone."
                )

            self.current_session.transcription = transcription
            logger.info(
                f"Audio captured successfully: '{transcription[:50]}...' ({len(transcription)} chars)"
            )
            return transcription

        except VoiceSessionError:
            raise
        except Exception as e:
            self._record_error("audio")
            logger.error(f"Unexpected error during audio capture: {e}")
            logger.debug(f"Audio capture traceback: {traceback.format_exc()}")
            await self.fail_session(f"Audio capture failed: {str(e)}")
            raise AudioCaptureError(f"Audio capture failed: {str(e)}") from e
        finally:
            try:
                self.asr_service.stop_streaming()
                logger.debug("ASR streaming stopped")
            except Exception as e:
                logger.error(f"Error stopping ASR streaming: {e}")

    async def get_response(self, system_prompt: str | None = None) -> str:
        """Get LLM response for transcription using LangChain 1.0 API with enhanced error handling"""
        if not self.current_session or not self.current_session.transcription:
            raise VoiceSessionError("No transcription available. Please capture audio first.")

        # Check LLM configuration
        if not self._check_llm_configured():
            logger.error("LLM not configured")
            await self.fail_session("LLM not configured")
            raise LLMAPIKeyMissingError(
                "LLM is not configured. Please add your API key and model in settings."
            )

        logger.info("Getting LLM response...")

        try:
            # Load settings to get configured provider and model
            settings_service = get_settings_service()
            settings = settings_service.get_settings()

            # Configure LLM with user settings if not already configured
            try:
                if not hasattr(self.llm_wrapper, "_config") or not self.llm_wrapper._config:
                    self.llm_wrapper.configure(
                        LLMProvider(
                            provider=settings.llm_provider,
                            model=settings.llm_model,
                            api_key=settings.llm_api_key,
                            temperature=0.7,
                        )
                    )
                    logger.info(f"LLM configured: {settings.llm_provider} / {settings.llm_model}")
            except Exception as e:
                logger.error(f"Failed to configure LLM: {e}")
                raise LLMAPIKeyMissingError(f"Failed to configure LLM: {e}") from e

            # Attempt to generate response with retry logic
            max_retries = 3
            retry_delay = 1.0
            last_error = None

            for attempt in range(max_retries):
                try:
                    logger.debug(f"LLM request attempt {attempt + 1}/{max_retries}")

                    response = await self.llm_wrapper.generate(
                        self.current_session.transcription,
                        system_prompt or "You are a helpful gaming companion assistant.",
                    )

                    # Verify response is valid
                    if not response:
                        raise VoiceSessionError("LLM returned empty response")

                    if not response.strip():
                        raise VoiceSessionError("LLM returned whitespace-only response")

                    self.current_session.llm_response = response
                    logger.info(f"LLM response received: {len(response)} chars")

                    # Reset error counts on success
                    self._error_counts = dict.fromkeys(self._error_counts, 0)

                    return response

                except LLMProviderError as e:
                    error_msg = str(e).lower()
                    last_error = e
                    self._record_error("llm")

                    # Check for specific error types
                    if (
                        "api key" in error_msg
                        or "authentication" in error_msg
                        or "unauthorized" in error_msg
                    ):
                        logger.error(f"LLM API key error: {e}")
                        await self.fail_session("Invalid LLM API key")
                        raise LLMAPIKeyMissingError(
                            f"Invalid or expired API key for {settings.llm_provider}. "
                            f"Please check your API key in settings."
                        ) from e

                    elif (
                        "rate limit" in error_msg
                        or "quota" in error_msg
                        or "too many requests" in error_msg
                    ):
                        logger.error(f"LLM rate limit error: {e}")
                        await self.fail_session("LLM rate limit exceeded")
                        raise NetworkError(
                            f"Rate limit exceeded for {settings.llm_provider}. "
                            f"Please wait a moment and try again."
                        ) from e

                    elif "model" in error_msg and (
                        "not found" in error_msg or "does not exist" in error_msg
                    ):
                        logger.error(f"LLM model error: {e}")
                        await self.fail_session(f"Invalid model: {settings.llm_model}")
                        raise VoiceSessionError(
                            f"Model '{settings.llm_model}' not found for provider '{settings.llm_provider}'. "
                            f"Please check your model name in settings."
                        ) from e

                    elif (
                        "network" in error_msg
                        or "connection" in error_msg
                        or "timeout" in error_msg
                        or "ssl" in error_msg
                    ):
                        self._record_error("network")
                        if attempt < max_retries - 1:
                            logger.warning(
                                f"Network error on attempt {attempt + 1}, retrying in {retry_delay}s"
                            )
                            await asyncio.sleep(retry_delay)
                            retry_delay *= 2  # Exponential backoff
                            continue
                        else:
                            await self.fail_session("Network connection failed")
                            raise NetworkError(
                                f"Network connection to {settings.llm_provider} failed after {max_retries} attempts. "
                                f"Please check your internet connection."
                            ) from e
                    else:
                        # Unknown LLM error, retry if possible
                        if attempt < max_retries - 1:
                            logger.warning(f"LLM error on attempt {attempt + 1}, retrying: {e}")
                            await asyncio.sleep(retry_delay)
                            retry_delay *= 2
                            continue
                        else:
                            raise

            # If we get here, all retries failed
            if last_error:
                raise last_error
            else:
                raise VoiceSessionError("Failed to get LLM response after all retries")

        except VoiceSessionError:
            raise
        except Exception as e:
            self._record_error("llm")
            error_msg = str(e).lower()

            # Check for API key errors
            if any(x in error_msg for x in ["api key", "authentication", "unauthorized", "401"]):
                await self.fail_session("LLM API key error")
                raise LLMAPIKeyMissingError(
                    f"API key error for {settings.llm_provider}: {e}"
                ) from e

            # Check for network errors
            if any(x in error_msg for x in ["network", "connection", "timeout", "dns", "ssl"]):
                self._record_error("network")
                await self.fail_session("Network error")
                raise NetworkError(
                    f"Network error connecting to {settings.llm_provider}: {e}"
                ) from e

            logger.error(f"Unexpected LLM error: {e}")
            logger.debug(f"LLM error traceback: {traceback.format_exc()}")
            await self.fail_session(f"LLM error: {str(e)}")
            raise VoiceSessionError(
                f"Failed to get response from {settings.llm_provider}: {e}"
            ) from e

    async def complete_session(self, audio_data: str | None = None) -> VoiceSession:
        """Complete the current session, transcribe audio, and generate response

        Args:
            audio_data: Base64-encoded audio data from frontend (webm/opus)
        """
        if not self.current_session:
            raise RuntimeError("No active session")

        session = self.current_session

        # Handle text-only mode: skip audio transcription
        if self._text_mode_only:
            logger.info("Text-only mode: waiting for text input instead of audio")
            # In text mode, the transcription should already be set by the caller
            # (via _handle_text_message in websocket_handler)
            session.status = "completed"
            self.current_session = None

            # Generate diary entry if transcription exists
            if session.transcription and session.llm_response:
                try:
                    await self._generate_diary_entry(session)
                    logger.info(f"Generated diary entry for session: {session.id}")
                except Exception as e:
                    logger.error(f"Failed to generate diary entry: {e}")

            logger.info(f"Voice session completed (text mode): {session.id}")
            return session

        # If audio data is provided, transcribe it
        if audio_data:
            try:
                import base64

                audio_bytes = base64.b64decode(audio_data)
                logger.info(f"Received audio data: {len(audio_bytes)} bytes")

                # Transcribe the audio
                transcription = self.asr_service.transcribe_blob(audio_bytes)
                session.transcription = transcription

                # Log the transcription prominently
                if transcription:
                    logger.info("=" * 60)
                    logger.info(f"🎤 用户语音输入: {transcription}")
                    logger.info("=" * 60)
                else:
                    logger.warning("⚠️ 未检测到语音内容")
                    session.fail("No speech detected in audio")
                    self.current_session = None
                    return session

            except Exception as e:
                logger.error(f"Audio transcription failed: {e}")
                session.fail(f"Transcription error: {e}")
                self.current_session = None
                return session

        # Generate LLM response if we have a transcription and no response yet
        if session.transcription and not session.llm_response:
            try:
                response = await self.get_response()
                session.llm_response = response
                logger.info(f"💬 AI回复: {response[:100]}...")
            except Exception as e:
                logger.error(f"Failed to get LLM response: {e}")
                session.fail(f"Response error: {e}")
                self.current_session = None
                return session

        session.status = "completed"
        self.current_session = None

        # Generate diary entry if transcription exists
        if session.transcription and session.llm_response:
            try:
                await self._generate_diary_entry(session)
                logger.info(f"Generated diary entry for session: {session.id}")
            except Exception as e:
                logger.error(f"Failed to generate diary entry: {e}")

        logger.info(f"Voice session completed: {session.id}")
        return session

    async def _generate_diary_entry(self, session: VoiceSession) -> None:
        """Generate and save diary entry from session"""
        try:
            diary_service = get_diary_service()

            # Add session to diary
            diary_service.add_session_to_diary(
                transcription=session.transcription,
                response=session.llm_response,
                session_id=session.id,
            )

            # Save diary (this also exports to Markdown)
            diary_service.save_diary()

            # Save to memory system (replaces FAISS)
            from services.event_extraction import get_event_extraction_service
            from services.memory_service import get_memory_service

            memory_service = get_memory_service()
            if session.transcription and session.llm_response:
                try:
                    # Store raw conversation
                    await memory_service.store_memory(
                        text=f"Player: {session.transcription}\nAssistant: {session.llm_response}",
                        session_id=session.id,
                        source_type="session_raw",
                        metadata={"type": "voice_session"},
                    )

                    # Extract and store events (T042, T043)
                    event_service = get_event_extraction_service()
                    events = await event_service.extract_events(
                        transcription=session.transcription,
                        response=session.llm_response,
                        session_id=session.id,
                    )

                    if events:
                        for event in events:
                            try:
                                await memory_service.store_memory(
                                    text=f"[{event.event_type}] {event.description}",
                                    session_id=session.id,
                                    source_type="event_extracted",
                                    metadata={
                                        "event_type": event.event_type,
                                        "confidence": event.confidence,
                                        "original_session": session.id,
                                    },
                                )
                                logger.debug(
                                    f"Stored event: {event.event_type} - {event.description[:50]}"
                                )
                            except Exception as e:
                                logger.warning(f"Failed to store event: {e}")

                        logger.info(
                            f"Extracted and stored {len(events)} events for session {session.id}"
                        )
                except Exception as e:
                    logger.warning(f"Failed to store to memory: {e}")

            diary_service.get_or_create_diary()
            logger.info(f"Session {session.id} saved to diary and memory system")
        except Exception as e:
            logger.error(f"Error generating diary entry: {e}")
            logger.debug(f"Diary generation traceback: {traceback.format_exc()}")
            raise

    async def fail_session(self, error: str) -> VoiceSession:
        """Fail the current session"""
        if not self.current_session:
            raise RuntimeError("No active session")

        self.current_session.fail(error)
        session = self.current_session
        self.current_session = None

        logger.error(f"Voice session failed: {error}")
        return session

    def get_current_session(self) -> VoiceSession | None:
        """Get the current active session"""
        return self.current_session


# Singleton instance
_voice_session_service: VoiceSessionService | None = None


def get_voice_session_service() -> VoiceSessionService:
    """Get or create voice session service singleton"""
    global _voice_session_service
    if _voice_session_service is None:
        _voice_session_service = VoiceSessionService()
    return _voice_session_service
