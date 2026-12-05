import wave
from io import BytesIO
from struct import pack

import pytest
from ai_page_narration import generate_page_narration, normalize_narration_wav, SAMPLE_RATE


def sample(channels=1, rate=SAMPLE_RATE, frames=240):
    out = BytesIO()
    with wave.open(out, "wb") as audio:
        audio.setparams((channels, 2, rate, frames, "NONE", "not compressed"))
        audio.writeframes(b"\x00\x00" * channels * frames)
    return out.getvalue()


@pytest.fixture
def context(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("ENABLE_AI_NARRATION", "true")
    monkeypatch.setenv("AI_NARRATION_EMERGENCY_STOP", "false")
    calls = []
    def render(**kwargs):
        calls.append(kwargs)
        return sample()
    return calls, dict(renderer=render, permission=lambda: True,
                       text_moderator=lambda _: True, reserve_attempt=lambda: True,
                       audio_moderator=lambda _: True)


@pytest.mark.parametrize("language,text", [("ru", "Лисёнок вернулся домой."), ("uz", "Tulki uyga qaytdi."), ("en", "The fox went home.")])
def test_languages(context, language, text):
    calls, kwargs = context
    assert generate_page_narration(text, language, "gentle", **kwargs) == sample()
    assert calls == [{"text": text, "language": language, "voice": "gentle"}]


@pytest.mark.parametrize("field,value", [("APP_ENV", "production"), ("ENABLE_AI_NARRATION", "false"), ("AI_NARRATION_EMERGENCY_STOP", "true")])
def test_gates(context, monkeypatch, field, value):
    calls, kwargs = context
    monkeypatch.setenv(field, value)
    with pytest.raises(RuntimeError):
        generate_page_narration("A fox", "en", "clear", **kwargs)
    assert not calls


@pytest.mark.parametrize("callback", ["permission", "text_moderator", "reserve_attempt", "audio_moderator"])
def test_denial(context, callback):
    calls, kwargs = context
    kwargs[callback] = lambda *args: False
    with pytest.raises(PermissionError):
        generate_page_narration("A fox", "en", "clear", **kwargs)
    assert len(calls) == int(callback == "audio_moderator")


def test_contact_and_custom_voice_blocked(context):
    calls, kwargs = context
    with pytest.raises(ValueError):
        generate_page_narration("Visit https://example.invalid", "en", "clear", **kwargs)
    with pytest.raises(ValueError):
        generate_page_narration("A fox", "en", "custom-child-voice", **kwargs)
    assert not calls


def test_revocation_during_reservation(context):
    calls, kwargs = context
    state = {"allowed": True}
    kwargs["permission"] = lambda: state["allowed"]
    def reserve():
        state["allowed"] = False
        return True
    kwargs["reserve_attempt"] = reserve
    with pytest.raises(PermissionError):
        generate_page_narration("A fox", "en", "clear", **kwargs)
    assert not calls


def test_timeout_not_retried(context):
    calls, kwargs = context
    def fail(**request):
        calls.append(request)
        raise TimeoutError("synthetic")
    kwargs["renderer"] = fail
    with pytest.raises(TimeoutError):
        generate_page_narration("A fox", "en", "clear", **kwargs)
    assert len(calls) == 1


@pytest.mark.parametrize("data", [b"not WAV", sample(channels=2), sample(rate=44100), sample(frames=0), sample()[:-1]])
def test_invalid_wav(data):
    with pytest.raises(ValueError):
        normalize_narration_wav(data)


def test_strips_extra_chunks():
    original = sample()
    metadata = b"JUNK" + pack("<I", 8) + b"metadata"
    modified = original[:4] + pack("<I", len(original) + len(metadata) - 8) + original[8:36] + metadata + original[36:]
    assert normalize_narration_wav(modified) == original
