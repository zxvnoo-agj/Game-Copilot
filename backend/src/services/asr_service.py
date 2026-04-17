import logging
from typing import Optional, Generator
import threading
import json

logger = logging.getLogger(__name__)


class ASRServiceError(Exception):
    """Base exception for ASR service errors"""

    pass


class ASRService:
    """Vosk ASR service for offline speech-to-text"""

    _instance: Optional["ASRService"] = None
    _lock = threading.Lock()
    _initialized = False
    _model = None
    _recognizer = None
    _audio_stream = None
    model_name = "vosk-model-small-cn"

    def __new__(cls, model_name: str = "vosk-model-small-cn") -> "ASRService":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    instance = super().__new__(cls)
                    cls._instance = instance
                    # Initialize only once
                    cls.model_name = model_name
                    cls._init_model_static(model_name)
        return cls._instance

    @classmethod
    def _init_model_static(cls, model_name: str) -> None:
        """Load Vosk model (class method to ensure single initialization)"""
        if cls._initialized:
            return

        try:
            from vosk import Model, KaldiRecognizer

            logger.info(f"Loading Vosk model: {model_name}")

            # Try loading with model path first
            import os

            model_path = os.path.expanduser(f"~/.cache/vosk/{model_name}")

            if os.path.exists(model_path):
                logger.info(f"Loading model from path: {model_path}")
                cls._model = Model(model_path=model_path)
            else:
                logger.info(f"Loading model by language: cn")
                cls._model = Model(lang="cn")

            cls._recognizer = KaldiRecognizer(cls._model, 16000)
            cls._initialized = True
            logger.info(f"Vosk ASR model loaded successfully: {model_name}")

        except Exception as e:
            logger.error(f"Failed to load Vosk model: {e}", exc_info=True)
            cls._initialized = False

    def is_model_loaded(self) -> bool:
        """Check if the ASR model is loaded and ready"""
        return self._initialized and self._model is not None and self._recognizer is not None

    def start_streaming(self, sample_rate: int = 16000) -> None:
        """Start audio capture stream"""
        if not self._initialized:
            raise ASRServiceError("ASRService not initialized - model not loaded")

        try:
            import pyaudio

            self._audio = pyaudio.PyAudio()
            self._audio_stream = self._audio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=sample_rate,
                input=True,
                frames_per_buffer=4000,
            )
            logger.info("Audio stream started")
        except Exception as e:
            logger.error(f"Failed to start audio stream: {e}")
            raise ASRServiceError(f"Failed to start audio stream: {e}") from e

    def transcribe_streaming(self) -> Generator[str, None, None]:
        """Transcribe audio in real-time"""
        if not self._initialized:
            raise ASRServiceError("ASRService not initialized or stream not started")

        try:
            while True:
                data = self._audio_stream.read(4000, exception_on_overflow=False)

                if self._recognizer.AcceptWaveform(data):
                    result = json.loads(self._recognizer.Result())
                    if result.get("text"):
                        yield result["text"]
                else:
                    partial = json.loads(self._recognizer.PartialResult())
                    if partial.get("partial"):
                        yield partial["partial"]
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            raise ASRServiceError(f"Transcription error: {e}") from e

    def stop_streaming(self) -> None:
        """Stop audio capture stream"""
        if self._audio_stream:
            self._audio_stream.stop_stream()
            self._audio_stream.close()
            self._audio_stream = None

        if hasattr(self, "_audio") and self._audio:
            self._audio.terminate()

        logger.info("Audio stream stopped")

    def transcribe_file(self, audio_path: str) -> str:
        """Transcribe an audio file"""
        if not self._initialized:
            raise ASRServiceError("ASRService not initialized - model not loaded")

        import wave

        transcription = []

        with wave.open(audio_path, "rb") as wf:
            for _ in range(int(wf.getnframes() / wf.getframerate() * 100)):
                data = wf.readframes(4000)
                if not data:
                    break

                if self._recognizer.AcceptWaveform(data):
                    result = json.loads(self._recognizer.Result())
                    if result.get("text"):
                        transcription.append(result["text"])

        return " ".join(transcription)

    def transcribe_blob(self, audio_bytes: bytes, sample_rate: int = 16000) -> str:
        """Transcribe raw audio bytes (e.g. webm/opus from browser)

        Args:
            audio_bytes: Raw audio data
            sample_rate: Sample rate of the audio

        Returns:
            Transcription text
        """
        if not self._initialized:
            raise ASRServiceError("ASRService not initialized - model not loaded")

        try:
            # Reset recognizer for new audio
            self._recognizer.Reset()

            transcription_parts = []
            chunk_size = 4000

            for i in range(0, len(audio_bytes), chunk_size):
                chunk = audio_bytes[i : i + chunk_size]
                if self._recognizer.AcceptWaveform(chunk):
                    result = json.loads(self._recognizer.Result())
                    if result.get("text"):
                        transcription_parts.append(result["text"])

            # Get any remaining partial result
            final_result = json.loads(self._recognizer.FinalResult())
            if final_result.get("text"):
                transcription_parts.append(final_result["text"])

            transcription = " ".join(transcription_parts).strip()
            logger.info(f"Transcribed blob: '{transcription}'")
            return transcription

        except Exception as e:
            logger.error(f"Blob transcription error: {e}")
            raise ASRServiceError(f"Blob transcription failed: {e}") from e

    @property
    def is_initialized(self) -> bool:
        """Check if the service is initialized"""
        return self._initialized


def get_asr_service() -> ASRService:
    """Get the ASR service instance"""
    return ASRService()
