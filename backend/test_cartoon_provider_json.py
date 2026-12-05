import json
import pytest
from cartoon_provider_json import decode_provider_metadata, MAX_METADATA_BYTES


def test_accepts_valid_operation_and_cloud_object_metadata():
    operation = {"name": "mock-operation", "done": True, "response": {"videos": [{"mimeType": "video/mp4"}]}}
    assert decode_provider_metadata(json.dumps(operation).encode()) == operation
    obj = {"size": "123", "generation": "456", "contentType": "video/mp4"}
    assert decode_provider_metadata(bytearray(json.dumps(obj).encode()), limit=65536) == obj


@pytest.mark.parametrize("raw", [
    b'{"done":false,"done":true}',
    b'{"response":{"videos":[],"videos":[{}]}}',
    b'{"size":"12","size":"20"}',
    b'{"number":NaN}', b'{"number":Infinity}', b'{"number":-Infinity}',
    b'{"number":1e999}', b'{"text":"\\ud800"}', b'{"\\udfff":true}',
    b'{"text":"\xff"}', b'[]', b'null', b'{} trailing',
    b'{"a":' + b'[' * 2000 + b'0' + b']' * 2000 + b'}',
    b'{"a":' + b'[' * 16 + b'0' + b']' * 16 + b'}',
])
def test_rejects_ambiguous_or_invalid_metadata(raw):
    with pytest.raises(ValueError):
        decode_provider_metadata(raw)


@pytest.mark.parametrize("raw,limit", [
    (b'{}', 1), (b'{}', MAX_METADATA_BYTES + 1), (b'', 32),
    ('{}', 32), (b'{}', True), (b' ' * (MAX_METADATA_BYTES + 1), MAX_METADATA_BYTES),
])
def test_rejects_out_of_bounds_input(raw, limit):
    with pytest.raises(ValueError):
        decode_provider_metadata(raw, limit=limit)
