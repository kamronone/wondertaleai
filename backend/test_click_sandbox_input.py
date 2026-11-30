import pytest
from click_sandbox_input import parse_click_form, MAX_REQUEST_BYTES


def test_original_signed_strings_preserved():
    assert parse_click_form(b'amount=39000.00&sign_time=2026-11-27+12%3A00%3A00&error=0&note=') == {
        'amount': '39000.00', 'sign_time': '2026-11-27 12:00:00', 'error': '0', 'note': ''}


@pytest.mark.parametrize('body', [
    b'', b'amount=1&amount=2', b'amount=1&%61mount=2',
    b'amount=%', b'amount=%2', b'amount=%GG', b'amount=%FF',
    b'amount=\xff', b'amount=1%00', b'amount=1%0A', b'bad+key=1',
    b'amount', b'amount=' + b'1'*1025,
    b'&'.join(('k%d=1' % i).encode() for i in range(33)),
    b'x=' + b'1'*MAX_REQUEST_BYTES,
])
def test_invalid_forms(body):
    with pytest.raises(ValueError):
        parse_click_form(body)
