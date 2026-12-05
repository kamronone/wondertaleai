"""Bounded form decoder for the isolated Click sandbox."""
import re
from urllib.parse import parse_qsl

MAX_REQUEST_BYTES = 16384


def parse_click_form(data):
    if not isinstance(data, (bytes, bytearray)) or len(data) > MAX_REQUEST_BYTES:
        raise ValueError("Invalid form size")
    try:
        raw = data.decode("utf-8")
        if re.search(r"%(?![0-9A-Fa-f]{2})", raw):
            raise ValueError("Malformed percent escape")
        pairs = parse_qsl(raw, keep_blank_values=True, strict_parsing=True,
                          max_num_fields=32, encoding="utf-8", errors="strict")
        result = {}
        for key, value in pairs:
            if (not re.fullmatch(r"[A-Za-z0-9_]{1,64}", key) or key in result
                    or len(value) > 1024 or any(ord(ch) < 32 or ord(ch) == 127 for ch in value)):
                raise ValueError("Invalid or duplicate form field")
            result[key] = value
        if not result:
            raise ValueError("Empty form")
        return result
    except (UnicodeError, ValueError):
        raise ValueError("Invalid form") from None
