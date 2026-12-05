import pytest
from fastapi import HTTPException
from admin_request_limiter import AdminRequestLimiter

def test_admin_limiter_is_bounded_and_expires():
    time = [100.0]
    limiter = AdminRequestLimiter(limit=2, window_seconds=60, clock=lambda: time[0])
    limiter.check()
    time[0] = 101.0
    limiter.check()
    for _ in range(5):
        with pytest.raises(HTTPException) as caught:
            limiter.check()
        assert caught.value.status_code == 429
        assert caught.value.headers["Retry-After"] == "59"
        assert len(limiter.attempts) == 2
    time[0] = 160.0
    limiter.check()
    assert len(limiter.attempts) == 2
    time[0] = 221.0
    limiter.check()
    assert len(limiter.attempts) == 1
