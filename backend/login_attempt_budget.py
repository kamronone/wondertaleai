"""Atomic admission before password hashing; caller owns the transaction."""


def reserve_login_attempt(c, sql, key, now, window, maximum):
    # Count admitted attempts, including in-flight requests. The unique key
    # serializes concurrent requests even for a nonexistent email address.
    cutoff = now - window
    row = sql(c, """INSERT INTO login_attempts(email_key,window_started,failures)
        VALUES(?,?,1) ON CONFLICT(email_key) DO UPDATE SET
        failures=CASE WHEN login_attempts.window_started<=? THEN 1 ELSE login_attempts.failures+1 END,
        window_started=CASE WHEN login_attempts.window_started<=? THEN excluded.window_started ELSE login_attempts.window_started END
        WHERE login_attempts.window_started<=? OR login_attempts.failures<?
        RETURNING window_started,failures""", (key,now,cutoff,cutoff,cutoff,maximum)).fetchone()
    return tuple(row) if row else None


def clear_confirmed_login(c, sql, key, ticket):
    # Do not erase attempts admitted after this request. A successful login
    # without newer attempts resets the budget as in the sequential flow.
    sql(c, "DELETE FROM login_attempts WHERE email_key=? AND window_started=? AND failures=?", (key,*ticket))
