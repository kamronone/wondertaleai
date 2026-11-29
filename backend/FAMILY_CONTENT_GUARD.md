# Family content guard pilot

Opt-in only in development or isolated preview, disabled by default.
Requires ENABLE_PARENT_PIN=true and ENABLE_FAMILY_TIME_LIMIT=true.
The server checks an active UTC-day lease bound to the authenticated session
or a valid session-bound parent PIN unlock before selected content operations.

Guarded: individual book read, text generation/continuation and enqueue,
cartoon plan/prepare and film read, private illustration request/read,
photo illustration request and private generated/mock previews.

Not yet guarded: GET /api/books (returns full story text, currently required
for login), book import, reading metadata, account management, deletion,
consent/revocation and job cancellation. Already downloaded content,
public classics, guest mode, and external devices remain outside enforcement.
In-flight requests and previously queued workers are not cancelled on expiry.
Do not market this as full parental control. Separate login/bootstrap metadata
from content retrieval before gating the bulk library endpoint.

Verify all flags and authenticated login, parent recovery, same/different
session lease, expiry and midnight rollover in isolated preview before release.
