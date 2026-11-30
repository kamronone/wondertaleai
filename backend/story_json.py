"""Bounded JSON decoding for untrusted story provider output."""
import json

MAX_STORY_JSON_BYTES = 160_000


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON property")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("Non-finite JSON constant")


def check_story_output_size(raw):
    if not isinstance(raw, str) or len(raw) > MAX_STORY_JSON_BYTES:
        raise ValueError("Invalid story output size")
    try:
        if len(raw.encode("utf-8")) > MAX_STORY_JSON_BYTES:
            raise ValueError("Invalid story output size")
    except UnicodeError:
        raise ValueError("Invalid story output encoding") from None


def decode_story_json(raw):
    check_story_output_size(raw)
    try:
        value = json.loads(raw, object_pairs_hook=_unique_object,
                           parse_constant=_reject_constant)
    except (ValueError, RecursionError):
        raise ValueError("Invalid story JSON") from None
    # The schema has exactly three fields and one flat array of strings.
    if not isinstance(value, dict) or set(value) != {"title", "language", "pages"}:
        raise ValueError("Invalid story JSON shape")
    if not isinstance(value["title"], str) or not isinstance(value["language"], str):
        raise ValueError("Invalid story JSON shape")
    pages = value["pages"]
    if not isinstance(pages, list) or not 8 <= len(pages) <= 20 or any(not isinstance(p, str) for p in pages):
        raise ValueError("Invalid story JSON shape")
    # JSON escapes can introduce lone surrogates even in UTF-8 input.
    for text in [value["title"], value["language"], *pages]:
        try:
            text.encode("utf-8")
        except UnicodeError:
            raise ValueError("Invalid story text encoding") from None
        if any(ord(ch) < 32 and ch not in "\t\n\r" for ch in text):
            raise ValueError("Invalid story text control character")
    return value
