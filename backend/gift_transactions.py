"""Atomic gift operations and paid-order verification for the billing sandbox."""
from functools import wraps


def atomic_gift_operation(operation):
    @wraps(operation)
    def wrapped(conn, *args, **kwargs):
        with conn.transaction():
            return operation(conn, *args, **kwargs)
    return wrapped


def locked_paid_gift(conn, digest):
    # Lock the gift, not the purchaser's order: payment/refund paths lock
    # the order before the gift. A refund must recheck gift state under lock.
    return conn.execute("""SELECT g.id,g.plan_id,g.plan_version,g.state,g.expires_at,g.redeemed_by,g.subscription_id
        FROM billing_gift_codes g JOIN billing_gift_orders go ON go.gift_id=g.id
        JOIN payment_orders o ON o.id=go.order_id AND o.owner_id=g.purchaser_id
        AND o.plan_id=g.plan_id AND o.plan_version=g.plan_version
        WHERE g.code_digest=%s AND o.state='paid' FOR UPDATE OF g""",(digest,)).fetchone()
