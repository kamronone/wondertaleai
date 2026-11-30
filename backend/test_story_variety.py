import pytest
from story_variety import validate_chapter_variety, page_word_guidance


@pytest.mark.parametrize("chapter", [
    "The little fox followed the quiet river through a green meadow until the friendly gardener opened the wooden gate and invited everyone inside.",
    "Маленький лисёнок шёл вдоль тихой реки через зелёный луг пока добрый садовник не открыл деревянные ворота и не пригласил всех друзей внутрь.",
    "Kiçkina tulki sokin daryo böylab yaşil yaylovdan ötdi va mehribon boğbon yoğoç darvozani oçib barça döstlarini içkariga taklif qildi, ular birga gullarni tomoşa qildilar.",
])
def test_number_and_punctuation_cannot_hide_copy(chapter):
    with pytest.raises(ValueError, match="near-duplicate"):
        validate_chapter_variety([chapter + " 123.", chapter.upper() + " 456!"])


def test_small_word_addition_cannot_hide_copy():
    chapter = "The little fox followed the quiet river through a green meadow until the friendly gardener opened the wooden gate and invited everyone inside."
    with pytest.raises(ValueError, match="near-duplicate"):
        validate_chapter_variety([chapter, chapter + " Tomorrow."])


def test_sequel_near_copy_rejected():
    earlier = "The little fox followed the quiet river through a green meadow until the friendly gardener opened the wooden gate and invited everyone inside."
    with pytest.raises(ValueError, match="near-duplicate"):
        validate_chapter_variety([earlier + " Together."], [earlier])


def test_shared_short_refrain_is_allowed():
    refrain = "Together we can help our friends."
    chapters = [
        "At dawn the fox found a bridge covered in leaves and brought a basket to carry them away. " + refrain,
        "The rabbit gathered seeds beside the pond and planted them under the window of the tiny cottage. " + refrain,
    ]
    validate_chapter_variety(chapters)


def test_short_chapters_are_not_judged_by_similarity():
    validate_chapter_variety(["A small fox came home.", "A small fox came home!"])


@pytest.mark.parametrize("age,expected", [(2, "35 to 65"), (5, "35 to 65"), (6, "65 to 100"), (8, "65 to 100"), (9, "80 to 150"), (14, "80 to 150")])
def test_age_guidance(age, expected):
    assert page_word_guidance(age) == expected
