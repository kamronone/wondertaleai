"""Local-only single-page narration contract. No default provider or storage."""
import os
from io import BytesIO
import wave

from story_moderation import validate_private_text
from narration_wav_chunks import validate_wav_chunks

LANGUAGES = frozenset(("ru", "uz", "en"))
VOICES = frozenset(("gentle", "clear"))
SAMPLE_RATE = 24_000
MAX_SECONDS = 180
MAX_WAV_BYTES = 9_000_000


def normalize_narration_wav(data):
    """Accept bounded mono PCM16 WAV and emit a metadata-free WAV."""
    if not isinstance(data, bytes) or not 44 <= len(data) <= MAX_WAV_BYTES:
        raise ValueError("Invalid narration size")
    if (data[:4] != b"RIFF" or data[8:12] != b"WAVE"
            or int.from_bytes(data[4:8], "little") != len(data) - 8):
        raise ValueError("Invalid narration container")
    validate_wav_chunks(data, SAMPLE_RATE)
    try:
        with wave.open(BytesIO(data), "rb") as src:
            if (src.getnchannels(), src.getsampwidth(), src.getframerate(), src.getcomptype()) != (1, 2, SAMPLE_RATE, "NONE"):
                raise ValueError("Unsupported narration format")
            frames = src.getnframes()
            if not 1 <= frames <= SAMPLE_RATE * MAX_SECONDS:
                raise ValueError("Invalid narration duration")
            pcm = src.readframes(frames)
            if len(pcm) != frames * 2:
                raise ValueError("Truncated narration")
        out = BytesIO()
        with wave.open(out, "wb") as dst:
            dst.setparams((1, 2, SAMPLE_RATE, frames, "NONE", "not compressed"))
            dst.writeframes(pcm)
        return out.getvalue()
    except (wave.Error, EOFError, OSError) as exc:
        raise ValueError("Invalid narration WAV") from exc


def generate_page_narration(text, language, voice, *, renderer, permission,
                            text_moderator, reserve_attempt, audio_moderator):
    """Trusted caller supplies owner-bound consent, ledger and review callbacks.

    A renderer is called at most once, without retries by this function.
    Its own SDK must also disable retries. A reservation is not refunded here.
    """
    def guard():
        if (os.getenv("APP_ENV", "") != "development"
                or os.getenv("ENABLE_AI_NARRATION", "false") != "true"
                or os.getenv("AI_NARRATION_EMERGENCY_STOP", "true") != "false"):
            raise RuntimeError("AI narration is disabled")
        if permission() is not True:
            raise PermissionError("Narration permission required")

    if not all(callable(fn) for fn in (renderer, permission, text_moderator, reserve_attempt, audio_moderator)):
        raise ValueError("Explicit narration callbacks required")
    guard()
    if (not isinstance(language, str) or language not in LANGUAGES
            or not isinstance(voice, str) or voice not in VOICES
            or not isinstance(text, str) or not 1 <= len(text.strip()) <= 1200
            or len(text) > 1200):
        raise ValueError("Invalid narration request")
    text = text.strip()
    validate_private_text([text])
    guard()
    if text_moderator(text) is not True:
        raise PermissionError("Narration text not approved")
    guard()
    if reserve_attempt() is not True:
        raise PermissionError("No fresh narration reservation")
    guard()
    raw = renderer(text=text, language=language, voice=voice)
    guard()
    clean = normalize_narration_wav(raw)
    guard()
    if audio_moderator(clean) is not True:
        raise PermissionError("Narration audio not approved")
    guard()
    return clean
