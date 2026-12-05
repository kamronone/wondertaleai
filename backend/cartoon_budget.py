"""Local configured estimates. No reservations, payments or provider calls."""
import os

def cartoon_budget(duration_seconds: int) -> dict:
    if type(duration_seconds) is not int or not 1 <= duration_seconds <= 160:
        raise ValueError("Invalid video duration")
    def configured(name: str, maximum: int):
        raw = os.getenv(name, "")
        if not raw.isascii() or not raw.isdecimal() or len(raw)>12:
            return None
        n=int(raw)
        return n if 0<n<=maximum else None
    rate=configured("CARTOON_ESTIMATE_MICRO_USD_PER_SECOND",10_000_000)
    ceiling=configured("CARTOON_ESTIMATE_MAX_JOB_MICRO_USD",1_600_000_000)
    estimate=duration_seconds*rate if rate is not None else None
    state="unconfigured" if estimate is None or ceiling is None else ("within_limit" if estimate<=ceiling else "exceeds_limit")
    return {"estimated_micro_usd":estimate,"estimate_limit_micro_usd":ceiling,"estimate_state":state}
