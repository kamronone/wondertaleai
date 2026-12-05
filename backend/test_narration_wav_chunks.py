from struct import pack
import pytest
from narration_wav_chunks import validate_wav_chunks


def chunk(kind, payload):
    return kind + pack("<I", len(payload)) + payload + (b"\x00" if len(payload) % 2 else b"")


def riff(*chunks):
    body = b"WAVE" + b"".join(chunks)
    return b"RIFF" + pack("<I", len(body)) + body


FMT = chunk(b"fmt ", pack("<HHIIHH", 1, 1, 24000, 48000, 2, 16))
DATA = chunk(b"data", b"\x00\x00" * 10)


def test_canonical_and_metadata():
    validate_wav_chunks(riff(FMT, DATA), 24000)
    validate_wav_chunks(riff(FMT, chunk(b"JUNK", b"abc"), DATA, chunk(b"LIST", b"INFO")), 24000)


@pytest.mark.parametrize("parts", [
    (FMT, FMT, DATA), (FMT, DATA, DATA), (DATA, FMT), (FMT,),
    (FMT, chunk(b"data", b"abc")), (FMT, chunk(b"data", b"")),
    (chunk(b"fmt ", pack("<HHIIHH", 1, 1, 24000, 1, 2, 16)), DATA),
    (FMT, DATA, b"JUNK"), (FMT, DATA, b"JUNK" + pack("<I", 50) + b"abc"),
    (FMT, DATA, b"JUNK" + pack("<I", 1) + b"x"),
    (FMT, *([chunk(b"JUNK", b"")] * 127), DATA),
])
def test_invalid_chunks(parts):
    with pytest.raises(ValueError):
        validate_wav_chunks(riff(*parts), 24000)
