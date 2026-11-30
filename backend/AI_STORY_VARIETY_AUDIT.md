# AI story variety audit

Base revision: 1e3c34d8e0f373279879f7cdc3f865a307c1b77f.

The existing real-client quality gate now checks near-verbatim chapters
inside a book and against earlier sequel chapters. Normalize NFKC and case,
ignore punctuation and numeric changes, compare multiset word trigrams.
For chapters with at least 18 alphabetic word tokens, reject overlap of
88% or more of the larger trigram count. Exact duplicate validation remains
unchanged, including for injected clients. Injected clients exercise the
new gate via the existing ENABLE_STORY_OUTPUT_QUALITY_CHECKS flag.
The 18-word and 88% thresholds are conservative local heuristics chosen
for this patch, not empirically calibrated. Short chapters, translations
and substantial paraphrases may evade detection; intentional near-verbatim
long refrains may be rejected.

Prompt age bands are approximate: ages 2–5 aim for 35–65 words per page,
6–8 for 65–100, 9–14 for 80–150; the existing 70–1200 character bounds,
exact 8/12/20 page counts, script/ending checks, moderation, request limits
and provider configuration are unchanged. Word ranges are prompt guidance,
not language-independent hard acceptance criteria.

Actual local run: Python 3.13.5, pytest 9.0.2, 13 passed in 0.04s.
Exact helper blob c23554b3ab6f8563d43a5dea1080c983ac77231c and
test blob 56aeeaea2ce3b54fd01012cbeb451ac883dff5df.
A separate integration regression was added to test_ai_generation.py,
but not run; the complete ai_generation module and legacy tests were
not run here. No actual provider requests, paid generation, output sample
review or age-readability validation. Semantic story coherence, language
identification, child safety and literary quality are not guaranteed.
No queue, billing, credentials, Neon, main, deployment or production changes.
