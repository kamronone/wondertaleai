from pin_attempt_budget import pin_budget, next_failure

def test_full_cooldown_from_fifth_failure():
    count, start = next_failure(4, 100, 999)
    assert (count, start) == (5, 999)
    assert pin_budget(count, start, 999) == (5, 999, 900)
    assert pin_budget(count, start, 1898) == (5, 999, 1)
    assert pin_budget(count, start, 1899) == (0, 1899, 0)

def test_window_and_clock_rollback():
    assert pin_budget(4, 100, 1000) == (0, 1000, 0)
    assert pin_budget(5, 1000, 999) == (5, 1000, 900)
    assert next_failure(1, 100, 200) == (2, 100)
