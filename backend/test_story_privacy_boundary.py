from types import SimpleNamespace

import pytest
from story_moderation import StoryModerationDenied, moderate_story_text, validate_private_text


@pytest.mark.parametrize("text", [
    "Email test@exam\u200bple.invalid",
    "Mail test@пример.рф",
    "Mail ｔｅｓｔ＠ｅｘａｍｐｌｅ．ｉｎｖａｌｉｄ",
    "Call +998\u202f00\u2011123\u201145\u201167",
    "Call 123\u200d456\u200b789",
    "Call １２３４５６７８９",
    "Visit ht\u200btps://example.invalid",
    "Write mailto:test@example.invalid",
    "Open tel:1234567",
    "Open tg://resolve?domain=example",
    "Open t.me/example",
    "Open wa.me/1234567",
])
def test_contact_details_block_before_moderation(text):
    calls = []
    client = SimpleNamespace(moderations=SimpleNamespace(create=lambda **kwargs: calls.append(kwargs)))
    with pytest.raises(StoryModerationDenied, match="Remove private contact"):
        moderate_story_text([text], client)
    assert not calls


@pytest.mark.parametrize("text", ["Амир и лисёнок нашли 7 звёзд.", "Tulki 12 ta gul topdi.", "The fox found 3 little stones.", "A story with a long dash — and gentle dialogue.", "A line\nAnother line."])
def test_ordinary_multilingual_story_allowed(text):
    validate_private_text([text])


@pytest.mark.parametrize("parts", [None, "story", [], ["a"] * 33, ["a" * 1201], [None], ["a\x00b"], ["a\ud800b"]])
def test_invalid_batches_are_denied(parts):
    with pytest.raises(StoryModerationDenied):
        validate_private_text(parts)


def test_safe_text_not_modified_for_provider():
    original = "Amir va uning do‘stlari birga yölga çiqdilar."
    calls = []
    def moderate(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(results=[SimpleNamespace(flagged=False)])
    moderate_story_text([original], SimpleNamespace(moderations=SimpleNamespace(create=moderate)))
    assert calls[0]["input"] == [original]
