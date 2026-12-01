import base64
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from PIL import Image
from illustration_planning import illustration_brief
from openai_illustration_adapter import OpenAIIllustrationAdapter, CURATED_PROMPTS

PROMPT=illustration_brief("00000000-0000-4000-8000-000000000001",1,"watercolor").prompt

def png():
    out=BytesIO()
    Image.new("RGB",(64,64),"white").save(out,format="PNG")
    return out.getvalue()

def setup():
    client=Mock()
    client.images.generate.return_value=SimpleNamespace(data=[
        SimpleNamespace(b64_json=base64.b64encode(png()).decode("ascii"))
    ])
    client.moderations.create.return_value=SimpleNamespace(results=[SimpleNamespace(flagged=False)])
    return client,OpenAIIllustrationAdapter(client,model="gpt-image-2.5-flare")

def test_curated_prompt_and_private_png_contract():
    client,adapter=setup()
    assert PROMPT in CURATED_PROMPTS
    assert adapter.moderate_prompt(PROMPT) is True
    assert adapter.render(PROMPT)==png()
    client.images.generate.assert_called_once_with(
        model="gpt-image-2.5-flare",prompt=PROMPT,n=1,size="1024x1024",
        quality="low",output_format="png",moderation="auto")
    assert adapter.moderate_image(png()) is True
    assert client.moderations.create.call_args.kwargs["input"][0]["image_url"]["url"].startswith("data:image/png;base64,")

def test_arbitrary_prompt_never_sent():
    client,adapter=setup()
    assert adapter.moderate_prompt(PROMPT+" private data") is False
    with pytest.raises(ValueError):
        adapter.render(PROMPT+" private data")
    client.images.generate.assert_not_called()
    client.moderations.create.assert_not_called()

@pytest.mark.parametrize("encoded",[None,"bad!","aGVsbG8=","A"*4000004])
def test_invalid_provider_image_fails_closed(encoded):
    client,adapter=setup()
    client.images.generate.return_value=SimpleNamespace(data=[SimpleNamespace(b64_json=encoded)])
    with pytest.raises(RuntimeError,match="output unavailable"):
        adapter.render(PROMPT)
    assert client.images.generate.call_count==1

@pytest.mark.parametrize("results",[None,[],[SimpleNamespace(flagged=True)],[SimpleNamespace()]])
def test_moderation_requires_explicit_approval(results):
    client,adapter=setup()
    client.moderations.create.return_value=SimpleNamespace(results=results)
    assert adapter.moderate_prompt(PROMPT) is False
    assert adapter.moderate_image(png()) is False

def test_invalid_image_not_sent_to_moderation():
    client,adapter=setup()
    assert adapter.moderate_image(b"invalid") is False
    client.moderations.create.assert_not_called()

def test_provider_timeout_not_retried():
    client,adapter=setup()
    client.images.generate.side_effect=TimeoutError("synthetic")
    with pytest.raises(RuntimeError,match="output unavailable"):
        adapter.render(PROMPT)
    assert client.images.generate.call_count==1

def test_explicit_supported_model_required():
    with pytest.raises(ValueError):
        OpenAIIllustrationAdapter(Mock(),model="gpt-image-1")
