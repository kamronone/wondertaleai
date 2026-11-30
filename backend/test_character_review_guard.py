import pytest
from character_review_guard import review_with_permission


def test_success_checks_permission_on_both_sides():
    events = []
    def guard():
        events.append("permission")
    def review(data):
        events.append(data)
        return True
    assert review_with_permission(guard, review, b"synthetic", "denied") is True
    assert events == ["permission", b"synthetic", "permission"]


def test_revocation_before_review_blocks_transfer():
    calls = []
    def guard():
        raise PermissionError("revoked")
    with pytest.raises(PermissionError, match="revoked"):
        review_with_permission(guard, lambda data: calls.append(data), b"synthetic", "denied")
    assert calls == []


def test_revocation_during_review_blocks_next_step():
    state = {"permitted": True}
    calls = []
    def guard():
        if not state["permitted"]:
            raise PermissionError("revoked")
    def review(data):
        calls.append(data)
        state["permitted"] = False
        return True
    with pytest.raises(PermissionError, match="revoked"):
        review_with_permission(guard, review, b"synthetic", "denied")
    assert calls == [b"synthetic"]


@pytest.mark.parametrize("decision", [False, None, 1, "true"])
def test_ambiguous_or_negative_review_is_denied(decision):
    with pytest.raises(PermissionError, match="denied"):
        review_with_permission(lambda: None, lambda _: decision, b"synthetic", "denied")


def test_callback_exception_is_not_retried():
    calls = []
    def review(data):
        calls.append(data)
        raise TimeoutError("synthetic timeout")
    with pytest.raises(TimeoutError):
        review_with_permission(lambda: None, review, b"synthetic", "denied")
    assert len(calls) == 1
