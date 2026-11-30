"""Strict JSON decoding for the local Payme sandbox, without database access."""
import json
import math

MAX_REQUEST_BYTES = 65536


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON member")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("Non-finite JSON number")


def parse_payme_payload(data):
    if not isinstance(data, (bytes, bytearray)) or len(data) > MAX_REQUEST_BYTES:
        raise ValueError("Invalid request body")
    try:
        payload = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_object,
                             parse_constant=_reject_constant)
        stack = [(payload, 0)]
        while stack:
            value, depth = stack.pop()
            if depth > 16 or (isinstance(value, float) and not math.isfinite(value)):
                raise ValueError("JSON nesting or numeric limit exceeded")
            if isinstance(value, dict):
                stack.extend((child, depth + 1) for child in value.values())
            elif isinstance(value, list):
                stack.extend((child, depth + 1) for child in value)
        return payload
    except (UnicodeError, ValueError, RecursionError):
        raise ValueError("Invalid JSON request") from None


def rpc_id(payload):
    value = payload.get("id") if isinstance(payload, dict) else None
    return value if type(value) is int else None
