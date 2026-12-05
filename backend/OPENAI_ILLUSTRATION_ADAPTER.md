# OpenAI illustration adapter (candidate, disabled)

The adapter accepts only exact combinations from the existing reviewed
fictional scene catalog. It never accepts a child photo, name, private chapter,
or arbitrary prompt. It produces one bounded PNG and exposes separate text
and image moderation functions. It does not start a worker or select a model
automatically. Mock-only tests do not establish provider access or safety.

Before any paid pilot: obtain explicit approval, verify API entitlement and
cost, use an isolated database and project, construct an OpenAI client with
max_retries=0 and a bounded timeout, and require an additional independent
image review gate. Provider moderation alone is not a guarantee of child
safety. Keep worker and illustration flags off until the release gates pass.
Do not activate personal likeness/photo generation with this adapter.
See https://developers.openai.com/api/docs/guides/image-generation and
https://developers.openai.com/api/docs/guides/moderation.

The internal one-shot function process_one_openai_illustration_job now
connects the adapter to the existing worker. It requires APP_ENV=preview,
ENABLE_OPENAI_ILLUSTRATION_ADAPTER=true, an explicit zero-retry client,
an explicit model and a separate independent review callback. The worker
also enforces its existing consent, quota and emergency-stop gates.
No API endpoint, cron schedule or automatic client construction is added.
The synthetic lifecycle test exercises storage and account isolation.
