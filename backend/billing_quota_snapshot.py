"""Shared paid story allowance read model; no provider calls or writes."""


def quota_snapshot(conn, owner, now, *, lock=False):
    query = """SELECT s.id,s.plan_id,s.plan_version,s.period_start,s.period_end,p.story_limit,
        (SELECT COUNT(*) FROM quota_reservations q
         WHERE q.subscription_id=s.id AND q.owner_id=s.owner_id
         AND q.period_start=s.period_start AND q.state='committed'),
        (SELECT COUNT(*) FROM quota_reservations q
         WHERE q.subscription_id=s.id AND q.owner_id=s.owner_id
         AND q.period_start=s.period_start AND q.state='reserved'),
        (EXISTS (SELECT 1 FROM billing_order_entitlements e
         JOIN payment_orders o ON o.id=e.order_id
         WHERE e.subscription_id=s.id AND o.state='refunded')
         OR EXISTS (SELECT 1 FROM billing_order_entitlements e
         JOIN payment_orders o ON o.id=e.order_id
         JOIN refunds r ON r.order_id=o.id
         WHERE e.subscription_id=s.id AND r.state IN ('pending','completed')
         GROUP BY o.id,o.amount_minor HAVING SUM(r.amount_minor)>=o.amount_minor))
        FROM subscriptions s JOIN billing_plans p ON p.id=s.plan_id AND p.version=s.plan_version
        WHERE s.owner_id=%s AND s.status='active' AND s.period_start<=%s AND s.period_end>%s"""
    if lock:
        query += " FOR UPDATE OF s"
    row = conn.execute(query, (owner, now, now)).fetchone()
    if row is None:
        return None
    sid, plan, version, start, end, limit, used, reserved, blocked = row
    return dict(subscription_id=sid, plan=plan, plan_version=version,
                period_start=start, period_end=end, story_limit=limit,
                used=used, reserved=reserved, refund_blocked=bool(blocked),
                remaining=0 if blocked else max(0, limit-used-reserved))
