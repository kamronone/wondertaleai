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
