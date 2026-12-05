"""Bounded, unambiguous JSON metadata for the isolated video pilot."""
import json
import math

MAX_METADATA_BYTES = 256 * 1024


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate provider metadata field")
        result[key] = value
    return result


def _constant(_value):
    raise ValueError("Invalid provider metadata number")


def _finite_float(value):
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("Invalid provider metadata number")
    return result


def decode_provider_metadata(raw, *, limit=MAX_METADATA_BYTES):
    if (not isinstance(raw, (bytes, bytearray)) or type(limit) is not int
            or not 1 <= limit <= MAX_METADATA_BYTES or not 0 < len(raw) <= limit):
        raise ValueError("Invalid provider metadata size")
    try:
        result = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                            parse_constant=_constant, parse_float=_finite_float)
        if not isinstance(result, dict):
            raise ValueError("Expected provider metadata object")
        pending = [(result, 1)]
        while pending:
            value, depth = pending.pop()
            if depth > 16:
                raise ValueError("Provider metadata nesting exceeds limit")
            if isinstance(value, dict):
                for key, item in value.items():
                    key.encode("utf-8")
                    pending.append((item, depth + 1))
            elif isinstance(value, list):
                pending.extend((item, depth + 1) for item in value)
            elif isinstance(value, str):
                value.encode("utf-8")
        return result
    except (ValueError, UnicodeError, RecursionError):
        raise ValueError("Invalid provider metadata") from None
