"""Offline adapter tests. Only synthetic colored squares and injected fake clients."""
import base64
from dataclasses import replace
from io import BytesIO
from types import SimpleNamespace

import pytest
from PIL import Image, PngImagePlugin

from private_character_sheet_edits import create_character_sheet, edit_character_sheet_page


def picture(color, secret=None):
    out = BytesIO()
    info = PngImagePlugin.PngInfo()
    if secret:
        info.add_text("private", secret)
    Image.new("RGB", (128, 128), color).save(out, format="PNG", pnginfo=info)
    return out.getvalue()


class FakeImages:
    def __init__(self):
        self.calls = []
    def edit(self, **kwargs):
        self.calls.append((kwargs["image"].name, kwargs["image"].read(), kwargs["prompt"]))
        return SimpleNamespace(data=[SimpleNamespace(
            b64_json=base64.b64encode(picture("blue")).decode("ascii"))])


@pytest.fixture
def context(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    for flag in ("ENABLE_DEV_PHOTO_UPLOAD", "ENABLE_PRIVATE_REFERENCE_IMAGE_EDITS",
                 "ENABLE_OPENAI_IMAGE_PROVIDER", "ENABLE_CHARACTER_SHEET_EDITS"):
        monkeypatch.setenv(flag, "true")
    monkeypatch.setenv("ILLUSTRATION_EMERGENCY_STOP", "false")
    monkeypatch.delenv("OPENAI_IMAGE_MODEL", raising=False)
    images = FakeImages()
    reservations = []
    def reserve():
        reservations.append(True)
        return True
    return images, reservations, dict(client=SimpleNamespace(max_retries=0, images=images),
        permission=lambda: True, reserve_attempt=reserve,
        source_moderator=lambda _: True, prompt_moderator=lambda _: True,
        image_moderator=lambda _: True)


def make_sheet(kwargs):
    return create_character_sheet(picture("red", "PRIVATE_METADATA_SENTINEL"),
        style="storybook", hero_mode="astronaut", **kwargs)


def test_sheet_then_two_scenes_share_one_illustrated_reference(context):
    images, reservations, kwargs = context
    sheet = make_sheet(kwargs)
    for number in (1, 8):
        edit_character_sheet_page(sheet, scene_number=number, **kwargs)
    assert len(images.calls) == len(reservations) == 3
    assert images.calls[0][0] == "reference.jpg"
    assert b"PRIVATE_METADATA_SENTINEL" not in images.calls[0][1]
    assert images.calls[1][0] == images.calls[2][0] == "character-sheet.png"
    assert images.calls[1][1] == images.calls[2][1] == sheet.png
    assert images.calls[0][1] != images.calls[1][1]
    assert images.calls[1][2] != images.calls[2][2]


@pytest.mark.parametrize("environment", ["preview", "staging", "production", ""])
def test_no_calls_outside_development(context, monkeypatch, environment):
    images, reservations, kwargs = context
    monkeypatch.setenv("APP_ENV", environment)
    with pytest.raises(RuntimeError):
        make_sheet(kwargs)
    assert not images.calls and not reservations


@pytest.mark.parametrize("gate", ["permission", "reserve_attempt", "source_moderator", "prompt_moderator"])
def test_denial_prevents_provider_call(context, gate):
    images, _, kwargs = context
    kwargs[gate] = lambda *args: False
    with pytest.raises(PermissionError):
        make_sheet(kwargs)
    assert not images.calls


def test_revocation_after_reservation_prevents_provider_call(context):
    images, reservations, kwargs = context
    kwargs["permission"] = lambda: not reservations
    with pytest.raises(PermissionError):
        make_sheet(kwargs)
    assert len(reservations) == 1 and not images.calls


def test_rejected_output_is_not_returned(context):
    images, reservations, kwargs = context
    kwargs["image_moderator"] = lambda _: False
    with pytest.raises(PermissionError):
        make_sheet(kwargs)
    assert len(images.calls) == len(reservations) == 1


def test_altered_sheet_does_not_reach_provider(context):
    images, reservations, kwargs = context
    sheet = make_sheet(kwargs)
    with pytest.raises(ValueError, match="integrity"):
        edit_character_sheet_page(replace(sheet, png=picture("green")),
                                  scene_number=2, **kwargs)
    assert len(images.calls) == len(reservations) == 1


def test_provider_failure_is_not_retried(context):
    _, reservations, kwargs = context
    calls = []
    def fail(**_):
        calls.append(True)
        raise TimeoutError("simulated uncertain charge")
    kwargs["client"] = SimpleNamespace(max_retries=0, images=SimpleNamespace(edit=fail))
    with pytest.raises(TimeoutError):
        make_sheet(kwargs)
    assert len(calls) == len(reservations) == 1


def test_revocation_during_source_review_blocks_prompt_review_and_reservation(context):
    images, reservations, kwargs = context
    state = {"allowed": True}
    prompt_calls = []
    kwargs["permission"] = lambda: state["allowed"]
    def source_review(_):
        state["allowed"] = False
        return True
    kwargs["source_moderator"] = source_review
    kwargs["prompt_moderator"] = lambda prompt: prompt_calls.append(prompt) or True
    with pytest.raises(PermissionError):
        make_sheet(kwargs)
    assert not prompt_calls and not reservations and not images.calls


def test_revocation_during_output_review_blocks_return(context):
    images, reservations, kwargs = context
    state = {"allowed": True}
    kwargs["permission"] = lambda: state["allowed"]
    def output_review(_):
        state["allowed"] = False
        return True
    kwargs["image_moderator"] = output_review
    with pytest.raises(PermissionError):
        make_sheet(kwargs)
    assert len(images.calls) == len(reservations) == 1


def test_character_sheet_multipart_sdk_reuses_only_approved_reference(context):
    """Actual SDK wire encoding, synthetic images, no external transfer."""
    import hashlib
    import httpx
    import openai
    from email.parser import BytesParser
    from email.policy import default
    from private_reference_image_edits import PHOTO_EDIT_MODEL

    _, reservations, kwargs = context
    calls = []

    def handler(request):
        assert request.url.host == "wondertale-provider.invalid"
        assert request.url.path == "/v1/images/edits"
        assert request.method == "POST"
        assert request.headers["Authorization"] == "Bearer synthetic-test-key"
        message = BytesParser(policy=default).parsebytes(
            b"Content-Type: " + request.headers["Content-Type"].encode("ascii")
            + b"\r\nMIME-Version: 1.0\r\n\r\n" + request.read()
        )
        assert message.is_multipart()
        fields = {}
        uploads = []
        for part in message.iter_parts():
            name = part.get_param("name", header="content-disposition")
            payload = part.get_payload(decode=True)
            if part.get_filename():
                uploads.append((name, part.get_filename(), payload))
            else:
                fields[name] = payload.decode("utf-8")
        assert len(uploads) == 1
        assert uploads[0][0] in ("image", "image[]")
        assert fields["model"] == PHOTO_EDIT_MODEL
        assert fields["size"] == "1024x1024"
        assert fields["n"] == "1"
        assert fields["output_format"] == "png"
        assert len(reservations) == len(calls) + 1
        calls.append((uploads[0], fields["prompt"]))
        result = picture("blue" if len(calls) == 1 else "green", "OUTPUT_METADATA_SENTINEL")
        return httpx.Response(200, json={
            "created": 1700000000,
            "data": [{"b64_json": base64.b64encode(result).decode("ascii")}],
        })

    with openai.OpenAI(api_key="synthetic-test-key",
                       base_url="https://wondertale-provider.invalid/v1",
                       max_retries=0, timeout=90,
                       http_client=httpx.Client(transport=httpx.MockTransport(handler),
                                                trust_env=False)) as client:
        kwargs["client"] = client
        sheet = make_sheet(kwargs)
        assert hashlib.sha256(sheet.png).hexdigest() == sheet.sha256
        for page in (1, 8):
            result = edit_character_sheet_page(sheet, scene_number=page, **kwargs)
            assert b"OUTPUT_METADATA_SENTINEL" not in result
            with Image.open(BytesIO(result)) as image:
                assert image.convert("RGB").getpixel((0, 0)) == (0, 128, 0)
        assert len(calls) == len(reservations) == 3
        assert calls[0][0][1] == "reference.jpg"
        original = calls[0][0][2]
        assert b"PRIVATE_METADATA_SENTINEL" not in original
        with Image.open(BytesIO(original)) as image:
            assert image.format == "JPEG"
            assert not image.getexif()
        assert b"OUTPUT_METADATA_SENTINEL" not in sheet.png
        assert calls[1][0][1] == calls[2][0][1] == "character-sheet.png"
        assert calls[1][0][2] == calls[2][0][2] == sheet.png
        assert original != sheet.png
        assert calls[1][1] != calls[2][1]
        # Revoked permission prevents a new multipart request or reservation.
        kwargs["permission"] = lambda: False
        with pytest.raises(PermissionError):
            edit_character_sheet_page(sheet, scene_number=3, **kwargs)
        assert len(calls) == len(reservations) == 3


@pytest.mark.parametrize("retries",[None,1,2,True,False,"0"])
def test_sheet_rejects_retry_enabled_client_before_moderation_or_reservation(context,retries):
    images,reservations,kwargs=context
    kwargs["client"].max_retries=retries
    reviews=[]
    kwargs["source_moderator"]=lambda data: reviews.append(True) or True
    with pytest.raises(ValueError,match="retries must be disabled"):
        make_sheet(kwargs)
    assert not reviews and not reservations and not images.calls


def test_page_rejects_retry_enabled_client_before_transfer(context):
    images,reservations,kwargs=context
    sheet=make_sheet(kwargs)
    kwargs["client"].max_retries=2
    with pytest.raises(ValueError,match="retries must be disabled"):
        edit_character_sheet_page(sheet,scene_number=2,**kwargs)
    assert len(reservations)==len(images.calls)==1
