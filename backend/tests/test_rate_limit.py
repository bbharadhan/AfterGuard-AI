from app.core.rate_limit import SlidingWindowRateLimiter


def test_sliding_window_limit_expires_attempts() -> None:
    clock = [100.0]
    limiter = SlidingWindowRateLimiter(max_attempts=2, window_seconds=10, clock=lambda: clock[0])

    assert limiter.check_and_record(["account@example.test"]) is None
    assert limiter.check_and_record(["account@example.test"]) is None
    assert limiter.check_and_record(["account@example.test"]) == 10
    clock[0] += 10
    assert limiter.check_and_record(["account@example.test"]) is None


def test_limiter_tracks_multiple_keys_atomically_and_clear_resets_one() -> None:
    clock = [50.0]
    limiter = SlidingWindowRateLimiter(max_attempts=1, window_seconds=20, clock=lambda: clock[0])

    assert limiter.check_and_record(["pair:email:ip", "ip:ip"]) is None
    assert limiter.check_and_record(["pair:email:ip", "ip:ip"]) == 20
    limiter.clear(["pair:email:ip"])
    assert limiter.check_and_record(["pair:email:ip"]) is None
    assert limiter.check_and_record(["ip:ip"]) == 20


def test_rate_limiter_does_not_retain_supplied_identifiers() -> None:
    limiter = SlidingWindowRateLimiter(max_attempts=2, window_seconds=10)
    identifier = "sensitive-account@example.test"
    limiter.check_and_record([identifier])

    assert identifier not in str(limiter._attempts)
