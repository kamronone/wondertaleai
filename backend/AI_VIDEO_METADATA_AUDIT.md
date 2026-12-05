# Video provider metadata boundary

Base revision: d1efade916196755718fbdc3a04eaa181235ecf9.

Existing Veo code remains an isolated, explicitly authorized, single
fictional-clip development pilot. No story, child portrait or private
account media is introduced. Provider POST responses and cloud object
metadata now share a strict UTF-8 JSON decoder. Duplicate keys (including
nested keys), non-finite numbers, invalid Unicode, recursion errors,
non-object roots and metadata nesting beyond 16 levels are denied.
Existing 256 KiB provider response and 64 KiB object metadata bounds
are also checked by the decoder itself. Depth is checked after parsing,
not by a streaming JSON parser. Existing operation identity, bucket/path,
object generation, content hash, MP4 and independent review checks
remain in place. The provider response schema and model are unchanged.

Actual local execution: Python 3.13.5 / pytest 9.0.2, 22 passed in 0.06s.
Standalone parser and synthetic tests, exact Git blobs:
cartoon_provider_json.py 5e140877a9536a9cb94d4dac283998511e8bbf91;
test_cartoon_provider_json.py 5c44cac7b849d9c8a01d3d4c5dbb9a6647709923.
Added one cloud metadata integration regression, not run.
The full Veo adapter, real MP4 generation, ffmpeg, cloud retrieval, provider
compatibility, storage policy, budget and full-clip review have not been
verified here. No provider activation, external video call, credentials,
deployment, schema, main or live database changes. Personalized AI films
remain unimplemented as an end-to-end production feature.
