"""Bounded RIFF chunk validation for mono PCM16 narration."""
from struct import unpack_from


def validate_wav_chunks(data, sample_rate):
    offset = 12
    fmt = False
    audio = False
    chunks = 0
    while offset < len(data):
        chunks += 1
        if chunks > 128 or len(data) - offset < 8:
            raise ValueError("Invalid narration chunks")
        kind = data[offset:offset + 4]
        size = int.from_bytes(data[offset + 4:offset + 8], "little")
        start = offset + 8
        end = start + size
        next_offset = end + (size & 1)
        if next_offset > len(data):
            raise ValueError("Truncated narration chunk")
        if kind == b"fmt ":
            if fmt or audio or size != 16:
                raise ValueError("Invalid narration format chunk")
            expected = (1, 1, sample_rate, sample_rate * 2, 2, 16)
            if unpack_from("<HHIIHH", data, start) != expected:
                raise ValueError("Unsupported narration format")
            fmt = True
        elif kind == b"data":
            if not fmt or audio or not size or size % 2:
                raise ValueError("Invalid narration data chunk")
            audio = True
        offset = next_offset
    if not fmt or not audio or offset != len(data):
        raise ValueError("Missing narration chunks")
