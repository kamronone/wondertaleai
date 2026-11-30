"""Conservative local check for near-verbatim chapter reuse, not a plot judge."""
from collections import Counter
import re
import unicodedata

MIN_WORDS = 18
MIN_SIMILARITY_PERCENT = 88


def _fingerprint(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    # Ignore numbers, punctuation and formatting; preserve letters and accents.
    words = re.findall(r"[^\W\d_]+", normalized)
    if len(words) < MIN_WORDS:
        return None
    return Counter(zip(words, words[1:], words[2:]))


def _near_copy(left, right):
    if left is None or right is None:
        return False
    total = max(left.total(), right.total())
    overlap = (left & right).total()
    return overlap * 100 >= total * MIN_SIMILARITY_PERCENT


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
