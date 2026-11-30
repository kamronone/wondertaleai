import pytest
from story_variety import validate_chapter_variety


CHAPTER = ("At dawn the little fox followed a silver river through the quiet meadow. "
           "The gardener opened a wooden gate and invited the fox to gather fresh seeds "
           "beside the old apple tree.")
FILLER = "Meanwhile the rabbit packed a basket and counted the lanterns near the cottage."


@pytest.mark.parametrize("sequel", [False, True])
def test_padding_cannot_hide_long_copied_chapter(sequel):
    padded = CHAPTER + " " + FILLER
    with pytest.raises(ValueError, match="near-duplicate"):
        if sequel:
            validate_chapter_variety([padded], [CHAPTER])
        else:
            validate_chapter_variety([CHAPTER, padded])


@pytest.mark.parametrize("mark", ["\u200b", "\u2060", "\u00ad"])
def test_format_characters_cannot_hide_copied_chapter(mark):
    disguised = mark.join(CHAPTER)
    with pytest.raises(ValueError, match="near-duplicate"):
        validate_chapter_variety([CHAPTER, disguised])


def test_short_shared_passage_with_distinct_events_is_allowed():
    refrain = "Together we can help our friends."
    validate_chapter_variety([CHAPTER + " " + refrain, FILLER + " " + refrain])


def test_long_quote_with_mostly_distinct_context_is_allowed():
    extra = ("A moonlit owl unfolded a map beside the fireplace. Blue butterflies circled "
             "the tall clock while a turtle painted colorful tiles. A gentle wind carried "
             "the scent of lavender beyond the hills and the children watched the stars. "
             "They wrote a message for the baker and prepared a picnic under a striped tent. "
             "Everyone rested before crossing the mountain path in the morning.")
    validate_chapter_variety([CHAPTER, CHAPTER + " " + extra])
