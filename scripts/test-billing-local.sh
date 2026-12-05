#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/backend"
contracts=(
  backend/test_billing_test_migrations.py
  backend/test_subscription_lifecycle.py
  backend/test_payme_sandbox_input.py
  backend/test_click_sandbox_input.py
  backend/test_refund_atomicity.py
  backend/test_refund_request_link.py
  backend/test_promotion_atomicity.py
  backend/test_gift_transactions.py
  backend/test_billing_quota_snapshot.py
)
if [[ "${1:-}" == "--contracts" && $# == 1 ]]; then
  echo "Contract tests only; PostgreSQL and providers are not verified."
  exec python -m pytest "${contracts[@]}" -q -rs
fi
# GitHub Actions uses its own ephemeral service instead of nested Docker.
if [[ "${1:-}" == "--ci-service" && $# == 1 ]]; then
  if [[ "${GITHUB_ACTIONS:-}" != "true" || "${BILLING_LOCAL_TEST_DSN:-}" != "postgresql://billing_test:local_billing_test_only@127.0.0.1:55432/wondertale_billing_test" ]]; then
    echo "CI service mode requires the exact disposable GitHub database." >&2
    exit 2
  fi
  unset PGHOSTADDR PGSERVICE PGSERVICEFILE PGOPTIONS PGDATABASE PGUSER PGPASSWORD PGPORT PGHOST DATABASE_URL
  report_dir=$(mktemp -d)
  trap 'rm -rf -- "$report_dir"' EXIT
  python -m pytest "${contracts[@]}" backend/tests/test_billing_domain.py backend/tests/test_billing_click.py backend/tests/test_billing_postgres.py backend/tests/test_billing_concurrency.py backend/tests/test_billing_admin_auth.py backend/tests/test_billing_gift_api.py -q -rs --junitxml="$report_dir/results.xml"
  python - "$report_dir/results.xml" <<'PY'
import sys
import xml.etree.ElementTree as ET
cases = list(ET.parse(sys.argv[1]).getroot().iter('testcase'))
if not cases or any(case.find('skipped') is not None for case in cases):
    raise SystemExit('Billing CI incomplete: missing or skipped tests')
print(f'Billing CI: {len(cases)} tests, none skipped. External providers not certified.')
PY
  exit 0
fi
if [[ $# != 0 ]]; then
  echo "Usage: $0 [--contracts | --ci-service]" >&2
  exit 2
fi
if ! command -v docker >/dev/null || ! docker compose version >/dev/null; then
  echo "Full billing verification requires Docker Compose and disposable PostgreSQL." >&2
  exit 2
fi
# Unique project: cleanup must not stop another billing test run.
project="wondertale-billing-test-$$-$RANDOM"
compose=(docker compose -p "$project" -f compose.billing-test.yaml)
report_dir=$(mktemp -d)
cleanup() { "${compose[@]}" down --volumes; rm -rf -- "$report_dir"; }
trap cleanup EXIT
"${compose[@]}" up -d --wait
unset PGHOSTADDR PGSERVICE PGSERVICEFILE PGOPTIONS PGDATABASE PGUSER PGPASSWORD PGPORT PGHOST DATABASE_URL
export BILLING_LOCAL_TEST_DSN="postgresql://billing_test:local_billing_test_only@127.0.0.1:55432/wondertale_billing_test"
python -m pytest "${contracts[@]}" backend/tests/test_billing_domain.py backend/tests/test_billing_click.py backend/tests/test_billing_postgres.py backend/tests/test_billing_concurrency.py backend/tests/test_billing_admin_auth.py backend/tests/test_billing_gift_api.py -q -rs --junitxml="$report_dir/results.xml"
python - "$report_dir/results.xml" <<'PY'
import sys
import xml.etree.ElementTree as ET
root = ET.parse(sys.argv[1]).getroot()
cases = list(root.iter('testcase'))
if not cases or any(case.find('skipped') is not None for case in cases):
    raise SystemExit('Full billing verification incomplete: missing or skipped tests')
print(f'Full local billing suite: {len(cases)} tests, none skipped. External providers not certified.')
PY
