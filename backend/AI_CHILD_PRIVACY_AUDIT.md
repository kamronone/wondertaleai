# Child content privacy boundary audit

Base revision: b9447462a416e51401b942953356860d9ff93223.

The shared private text filter used by story generation (input, output and
sequel context), moderation and the local narration contract now checks
bounded batches of 1–32 strings, each at most 1200 characters. Invalid
control characters and lone surrogates are denied. For detection only,
NFKC-normalized text strips Unicode format characters, normalizes spaces
and dash punctuation. Email detection includes Unicode letter TLDs, and
contact URI patterns include mailto/tel/sms/tg and t.me/wa.me links.
Original approved text is not rewritten or logged. The existing provider
moderation decision and generation feature gates are unchanged.

This is a narrow heuristic privacy safeguard, not comprehensive PII
detection or child-safety assurance. It does not identify real names,
addresses, schools, all identifiers, disguised contacts split across
fields, arbitrary URLs or adversarial encoding. Some long numerical
strings and ordinary links may be conservatively rejected. The limits
match the existing moderation contract. No paid provider calls were made.

Actual local test run: Python 3.13.5 / pytest 9.0.2, 61 passed in 0.24s.
26 new privacy tests, 19 narration tests and 16 narration ledger tests.
Synthetic fixtures and fake callbacks only; no real child data.
Exact tested Git blobs:
story_moderation.py fab6bb85fe6eca4301f99893171dc7b3620a660f;
test_story_privacy_boundary.py 5a412c92b90e5bf008c30256784f0794c5457815;
ai_page_narration.py 5d642132c4d1b6e1eb808dcdd52ca6f610c6869a;
test_ai_page_narration.py dc80a1b55fdce7a3b6a90089ec5b4bb1829887ce;
narration_attempt_budget.py e46e15cded7e96afc8dd44545fdda9542fdccc94;
test_narration_attempt_budget.py 3232fdc20392a9cdb7a1ae68be1844d01e371b40.
The complete story-generation integration suite, provider moderation quality,
multilingual adversarial evaluation, human review of images/audio/video,
and child-safety release gate remain outstanding. No provider activation,
database changes, deployment or main change.
