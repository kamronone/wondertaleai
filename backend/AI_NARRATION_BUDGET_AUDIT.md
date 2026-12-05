# AI narration reservation audit

Base revision: 2b44f8cdd3ef4c90d3eb57914203fc17e5c83cd9.

Adds a development-only SQLite ledger for the narration reservation callback.
It requires explicit setup and a dedicated persistent local connection.
Identity is owner UUID, book UUID, page, SHA-256 content version, language
and voice preset. The same variant cannot reserve again, across connections
or days. The caller must verify ownership, actual immutable chapter content
and consent; the ledger itself does not authenticate a parent or verify
the text digest. It stores private identifiers and content version, not
raw text or audio. No retention/deletion workflow or public API is supplied.

BEGIN IMMEDIATE serializes reservations on one SQLite database. The day is
UTC. One immutable row represents a conservative estimated attempt, with
global and parent daily sums checked before insertion. No automatic refund.
All amounts are integer micro-USD from explicit environment configuration.
Local policy ceilings: one attempt 1,000,000; parent day 5,000,000; global
day 20,000,000. These are configuration bounds chosen for this patch,
not actual provider prices, payment authorization, or provider-enforced
caps. Defaults disabled/unconfigured; no real monetary limit set.
The ledger only covers narration, not existing text/image/video ledgers.
Separate databases would not share limits. Trusted operators must protect
the file and avoid resetting it; PostgreSQL and a unified cross-feature
budget, owner validation, storage retention, provider-side cost control
and reconciliation remain outstanding.

Actual local execution: Python 3.13.5 / pytest 9.0.2, 35 passed in 0.19s:
16 new ledger tests and 19 previous narration tests. Includes 12 concurrent
duplicate requests, parent/global caps, invalid config, committed reservation
before synthetic renderer, no second renderer call after uncertain timeout,
and unrelated transaction isolation. Local temporary SQLite only.
Verified blobs: narration_attempt_budget.py e46e15cded7e96afc8dd44545fdda9542fdccc94;
test_narration_attempt_budget.py 3232fdc20392a9cdb7a1ae68be1844d01e371b40;
ai_page_narration.py 5d642132c4d1b6e1eb808dcdd52ca6f610c6869a;
test_ai_page_narration.py dc80a1b55fdce7a3b6a90089ec5b4bb1829887ce;
story_moderation.py 303e3a8b1981d42362e4e586d163dffece4e7d93.
No real synthesis, provider request, production database migration,
automated scheduler, payments or deployment.
