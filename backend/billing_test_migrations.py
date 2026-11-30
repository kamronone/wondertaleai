"""Explicit sandbox billing migrations; never execute the private schema track."""
from pathlib import Path

BILLING_MIGRATIONS = (
    "001_billing.sql", "002_payme.sql", "003_click.sql",
    "004_order_entitlements.sql", "005_promotions.sql",
    "006_promotion_retry.sql", "007_gift_subscriptions.sql", "008_gift_orders.sql",
)


def load_billing_migrations(directory: Path):
    """Read and validate every file before the caller executes any SQL."""
    statements = []
    for name in BILLING_MIGRATIONS:
        source = (directory / name).read_text(encoding="utf-8")
        lines = [line.strip() for line in source.splitlines()
                 if line.strip() and not line.lstrip().startswith("--")]
        if len(lines) < 3 or lines[0] != "BEGIN;" or lines[-1] != "COMMIT;":
            raise ValueError(f"Invalid billing migration envelope: {name}")
        if any(line in ("BEGIN;", "COMMIT;", "ROLLBACK;") for line in lines[1:-1]):
            raise ValueError(f"Unexpected transaction statement: {name}")
        statements.append((name, "\n".join(lines[1:-1])))
    return tuple(statements)
