"""Conservative local check for near-verbatim chapter reuse, not a plot judge."""
from collections import Counter
import re
import unicodedata

MIN_WORDS = 18
MIN_SIMILARITY_PERCENT = 88
MIN_CONTAINMENT_TRIGRAMS = 24
MIN_CONTAINMENT_PERCENT = 92
MIN_LARGER_SHARE_PERCENT = 60


def _fingerprint(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    normalized = "".join(ch for ch in normalized if unicodedata.category(ch) != "Cf")
    # Ignore numbers, punctuation and formatting; preserve letters and accents.
    words = re.findall(r"[^\W\d_]+", normalized)
    if len(words) < MIN_WORDS:
        return None
    return Counter(zip(words, words[1:], words[2:]))


def _near_copy(left, right):
    if left is None or right is None:
        return False
    larger = max(left.total(), right.total())
    smaller = min(left.total(), right.total())
    overlap = (left & right).total()
    if overlap * 100 >= larger * MIN_SIMILARITY_PERCENT:
        return True
    # Long copied passages must not pass simply because filler was appended.
    # Require substantial overlap in both chapters to allow short refrains.
    return (overlap >= MIN_CONTAINMENT_TRIGRAMS
            and overlap * 100 >= smaller * MIN_CONTAINMENT_PERCENT
            and overlap * 100 >= larger * MIN_LARGER_SHARE_PERCENT)


def validate_chapter_variety(pages, earlier=()):
    """Reject long near-copies within a book or across a sequel boundary.

    Call only after bounded structural validation of both chapter collections.
    Short chapters, translations and substantial paraphrases are not detected.
    """
    seen = [_fingerprint(chapter) for chapter in earlier]
    for chapter in pages:
        current = _fingerprint(chapter)
        if any(_near_copy(current, previous) for previous in seen):
            raise ValueError("Story contains near-duplicate chapter text")
        seen.append(current)


def page_word_guidance(age):
    if age <= 5:
        return "35 to 65"
    if age <= 8:
        return "65 to 100"
    return "80 to 150"
