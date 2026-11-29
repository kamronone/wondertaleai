# Veo pilot: blocked until operator approval

Selected Google Vertex AI Veo 3.1 Fast, 720p silent, four seconds, one output.
Reference pricing checked 2026-11-29: USD 0.08/second for silent 720p.
Pricing and availability can change; confirm current actual project charges before enabling.
One fictional four-second clip: estimated USD 0.32, not a guaranteed charge.

References:
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/video/generate-videos-from-text
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/veo/3-1-generate
- https://cloud.google.com/model-garden/pricing
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/resources/zero-data-retention

The operator must establish a separate billing-enabled GCP project, restricted service identity,
private GCS bucket (uniform bucket-level access, public access prevention, short lifecycle),
review retention/abuse logging terms, verify model access and rate, and explicitly authorize spending.
All flags default off. No live credentials in repository. Use a short-lived OAuth token in local
environment only. The module accepts no story/user/photo input and never uses synthetic receipts.
One persistent claim per project in the local database; do not reset the ledger to retry.
A timeout or unknown receipt needs manual reconciliation. A local ledger is not a provider-enforced
spend cap. Do not run multiple databases against the same pilot project.
The status call does not download or release videos. A separate reviewed private import and
moderation path is required before production or integration with personal books.

## Explicit result retrieval

The separate result module checks the completed operation, exact configured bucket and
attempt prefix, provider filter count, MP4 metadata, object generation and MD5 integrity.
It downloads only through the authenticated Cloud Storage JSON API and limits clips to 8 MiB.
Both frame screening and full clip review are mandatory. Composite objects without MD5 are
rejected. The operator must explicitly enable the import flag. The returned bytes are not
published or associated with a user's library. No automatic deletion or retrieval is scheduled.
Reference: https://docs.cloud.google.com/storage/docs/json_api/v1/objects/get
