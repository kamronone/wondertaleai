# Authentication transaction audit

Implemented in the development branch, not deployed.
- Login verifies the password, then checks its exact current stored hash again
  under the account lock and inserts the session in that same transaction.
- Password change and recovery serialize on the same account lock, revoke
  existing sessions, and invalidate all outstanding recovery links atomically.
  A replacement session for password change is created inside that transaction.
- Password change rechecks the requesting session's active state under lock.
- Logout-all and recovery email issuance also use the account lock.
- Registration issues its initial session in its account creation transaction.

Verification: four tests of the extracted auth_transactions helper actually
passed locally using pytest (three SQLite tests and one mocked PostgreSQL SQL
contract). Full API tests and concurrent real PostgreSQL tests were not run.
No actual accounts or credentials were used. Remaining audit includes
concurrent rate limiting, registration collision handling, token expiration
boundaries, HTTP session revocation races for other routes and recovery mail
delivery failure. This is not a complete security audit.

## Concurrent login admission
Login reserves an attempt atomically before password verification, using the
existing keyed-email row and a single conditional INSERT/UPDATE RETURNING.
A crash or rejected credential consumes the reservation; a successful login
clears the budget only if its returned window and count still match. This is a
fixed 15-minute window, not a cooldown from the fifth failure. Requires SQLite
3.35+ or supported PostgreSQL. No schema migration is necessary.

Three tests of the exact helper/test source passed locally using SQLite 3.46.1:
24 parallel attempts (5 admitted, 19 refused), sequential reset with newer
attempt protection, and window expiry/account separation. Full API startup and
real PostgreSQL integration remain unverified. Account-wide limiting does not
replace global/IP limits, bot protection or registration/recovery abuse controls.
A successful login can reset the budget; in-flight requests already admitted
are not cancelled. No production database or credentials were used.
