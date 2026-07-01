import io
import logging
import os
import tempfile
import uuid
from pathlib import Path
from django.conf import settings

logger = logging.getLogger(__name__)


class VoiceService:
    def __init__(self):
        self.whisper_model = None
        self._load_whisper()

    def _load_whisper(self):
        try:
            from faster_whisper import WhisperModel

            model_size = settings.WHISPER_MODEL_SIZE
            self.whisper_model = WhisperModel(
                model_size_or_path=model_size,
                device="cpu",
                compute_type="int8",
            )
            logger.info(f"Whisper model '{model_size}' loaded")
        except Exception as e:
            logger.warning(f"Failed to load Whisper model: {e}")
            self.whisper_model = None

    def speech_to_text(self, audio_bytes: bytes, language: str = "hi") -> str:
        if self.whisper_model is None:
            logger.warning("Whisper not available, returning empty")
            return ""

        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name

            segments, info = self.whisper_model.transcribe(
                tmp_path, language=language, beam_size=5
            )
            text = " ".join(seg.text for seg in segments)
            os.unlink(tmp_path)
            return text.strip()
        except Exception as e:
            logger.error(f"STT failed: {e}")
            return ""

    def text_to_speech(self, text: str, lang: str = "hi-IN") -> bytes:
        try:
            import edge_tts

            communicate = edge_tts.Communicate(text, voice="hi-IN-SwaraNeural")
            audio_bytes = b""
            for chunk in communicate.stream_sync():
                if chunk["type"] == "audio":
                    audio_bytes += chunk["data"]
            return audio_bytes
        except ImportError:
            logger.warning("edge-tts not installed, generating silent audio")
            return b""
        except Exception as e:
            logger.error(f"TTS failed: {e}")
            return b""

    def text_to_speech_file(self, text: str, lang: str = "hi-IN") -> str:
        audio_bytes = self.text_to_speech(text, lang)
        if not audio_bytes:
            return ""

        filename = f"ai_{uuid.uuid4().hex}.mp3"
        filepath = Path(settings.MEDIA_ROOT) / "audio" / filename
        filepath.parent.mkdir(parents=True, exist_ok=True)

        with open(filepath, "wb") as f:
            f.write(audio_bytes)

        rel_path = f"{settings.MEDIA_URL}audio/{filename}"
        return rel_path
