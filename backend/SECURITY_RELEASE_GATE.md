# Security release gate — 2026-12-01

Scope: fix/private-book-access only. Do not activate providers or payments,
apply migrations to live Neon, or publish Production as part of this review.

The previous revision 7cc1439825335d5a0f9b71e203910dcd7e9e4481 passed the
frontend and private backend workflows, and both Netlify previews reported
success. These are automated checks, not a penetration-test certification.

## Added controls

- API responses deny framing and suppress referrer information. API requests
  continue to receive private/no-store and nosniff even for handled failures.
- Netlify frontend denies framing and referrer disclosure and disables
  camera, microphone, geolocation and payment APIs while these features
  are not used. Verify actual deployed headers and real-device behavior.
- Dependency audit job resolves npm and Python dependencies and reports
  known vulnerabilities. High/critical npm findings and any reported
  Python vulnerability fail the audit. No automatic dependency updates.
  Audit results are not yet verified. Frontend has no committed lockfile;
  an audit of a freshly resolved tree is not a guarantee of reproducibility.

## Remaining release gates

- Confirm this revision's CI, advisory findings and actual response headers.
  Resolve or document security findings; commit verified dependency locks
  before claiming reproducible releases. Review CSP separately against
  offline media, generated SVG, object URLs and configured API origins.
- Confirm live API origin isolation, owner authorization and session
  revocation on the isolated Preview with fictional test accounts.
- Keep real text/image/video providers disabled until approved test
  credentials, data handling, consent, budget caps and provider-specific
  smoke tests are verified. See AI_PREVIEW_SETUP.md and CARTOON_VEO_PILOT.md.
- Confirm legal operator information, privacy/retention and refund policy.
- Verify iPhone, Android and desktop. Do not equate CI success with real
  device or external security audit completion.


## Local narration compatibility (2026-12-03)

The original Netlify microphone prohibition conflicted with the studio's
explicitly consented local voice recording. The frontend header now limits
microphone access to self. The browser permission dialog, recording consent,
visibility cancellation and track cleanup still apply. Camera, geolocation
and payment APIs remain denied; framing and referrer protections remain.
Regression checks cover the configuration and existing recording safeguards.
Verify the actual deployed header and both allowed and denied microphone
permissions on iPhone, Android and desktop before release. No browser/device
verification or microphone recording was performed in this change.

Reference: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Permissions-Policy/microphone
