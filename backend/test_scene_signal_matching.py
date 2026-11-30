import re
import unicodedata
import pytest
from scene_signal_matching import ANCHORS, anchor_bonus


def tokens(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"[‘’ʻʼ`']", "'", text)
    text = text.replace("o'", "ö").replace("g'", "ğ")
    text = text.replace("sh", "ş").replace("ch", "ç").replace("ё", "е")
    return set(re.findall(r"[^\W\d_]+", text, flags=re.UNICODE))


@pytest.mark.parametrize("text,index", [
    ("The fox visited a library.", 4),
    ("Они подошли к водопаду.", 10),
    ("Ular köprik qurdilar.", 14),
    ("Ular ko‘prik qurdilar.", 14),
    ("The rabbit returned home.", 19),
    ("Девочка вернулась домой.", 19),
    ("Tulki uyga qaytdi.", 19),
])
def test_specific_events(text, index):
    assert anchor_bonus(tokens(text), index, tokens) == (80 if index in (14, 19) else 40)


def test_partial_event_does_not_get_bonus():
    assert anchor_bonus(tokens("The rabbit returned to the library."), 19, tokens) == 0


def test_generic_friend_does_not_get_bird_bonus():
    assert anchor_bonus(tokens("The friend met the rabbit."), 2, tokens) == 0


def test_bonus_is_bounded_and_catalog_is_complete():
    assert len(ANCHORS) == 20
    assert anchor_bonus(tokens("library library kutubxona библиотека"), 4, tokens) == 40


def test_building_a_bridge_outranks_crossing_a_bridge():
    words = tokens("Ular köprik qurdilar.")
    assert anchor_bonus(words, 14, tokens) > anchor_bonus(words, 3, tokens)
    assert anchor_bonus(tokens("They crossed a bridge."), 14, tokens) == 0
