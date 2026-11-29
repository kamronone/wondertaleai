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

## Bulk library follow-up
GET /api/books and POST /api/books now also use current_family_content.
When timer flags are enabled, the frontend validates identity through /api/me,
opens the account screen and loads story bodies only after the time gate allows
access. A PIN-unlocked parent may explicitly synchronize. Structured
family_time_required errors do not invalidate the authenticated account.
Deploy backend and frontend flags together; existing offline/guest content and
in-flight work remain outside this guard. The prior unguarded bulk-library
note above is superseded. Verify login with zero available time and first
load after allowance, reconnect, pending metadata, and expiry on real devices.

## Parent cabinet audit: timer and PIN boundaries
- The fifth failed PIN attempt starts a full 900-second cooldown. Backwards clock movement cannot shorten an already active cooldown.
- The PIN dependency rechecks active session under the account lock.
- A lease renewal that reaches the server just before expiry retries in one second if allowance remains, instead of showing a 30-second false exhaustion. No lease is extended client-side.
- Local isolated tests of the pure timing and cooldown helpers passed (2 Node and 2 pytest tests). This is not an API integration test, full frontend build, PostgreSQL or device test.
- Remaining gaps: child screen can temporarily unmount at lease boundaries; same-token multiple tabs share one lease; guest/public cached content is outside server control; parent management operations and device preferences are not universally PIN-guarded; parent-entered child progress is not automatic. Do not enable the pilot in production.
