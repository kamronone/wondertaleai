import pytest
from payme_sandbox_input import parse_payme_payload, rpc_id, MAX_REQUEST_BYTES


def test_valid_request_preserves_integer_amount():
    payload = parse_payme_payload(b'{"id":7,"method":"CreateTransaction","params":{"amount":3900000,"account":{"order_id":"synthetic"}}}')
    assert rpc_id(payload) == 7
    assert type(payload["params"]["amount"]) is int
    assert payload["params"]["amount"] == 3900000


@pytest.mark.parametrize("body", [
    b'{"id":1,"id":2}',
    b'{"params":{"amount":1,"amount":2}}',
    b'{"params":{"amount":NaN}}',
    b'{"params":{"amount":Infinity}}',
    b'{"params":{"amount":1e999}}',
    b'{"id":1,}',
    b'\xff',
    b'[' * 2000 + b']' * 2000,
    b' ' * (MAX_REQUEST_BYTES + 1),
])
def test_invalid_json_rejected(body):
    with pytest.raises(ValueError):
        parse_payme_payload(body)


@pytest.mark.parametrize("body", [b'{"id":true}', b'{"id":"1"}', b'[]', b'null'])
def test_invalid_rpc_id_not_echoed(body):
    assert rpc_id(parse_payme_payload(body)) is None
