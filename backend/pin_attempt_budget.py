"""Fixed-window failures, followed by a full cooldown from the fifth failure."""
WINDOW = 900
MAX_FAILURES = 5

def pin_budget(failures: int, started: int, now: int):
    if failures >= MAX_FAILURES:
        elapsed = max(0, now - started)
        remaining = max(0, WINDOW - elapsed)
        if remaining:
            return failures, started, remaining
        return 0, now, 0
    if now < started or now - started >= WINDOW:
        return 0, now, 0
    return failures, started, 0

def next_failure(failures: int, started: int, now: int):
    count = failures + 1
    return count, now if count >= MAX_FAILURES else started
