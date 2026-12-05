# AI illustration prompt boundary audit

Base revision: 40fcc05f811cdd7a3aded2a6faaaa2364b7cb033.

The generic illustration provider and prompt moderation adapter previously
accepted arbitrary inserted text if approved style/mascot/safety markers
were present. Both now require exact membership in a finite catalog
generated from the existing curated styles, fictional mascots, scenes and
safety suffix. Current catalog has 3 styles, 4 mascots and 20 scenes (240
combinations). The shared helper does not normalize or accept additional
text. No personal child data or freeform scene description is introduced.
This applies to the generic illustration adapters only, not the separate
photo/character-reference pipeline. No provider model or API setting,
moderation requirement, quota, consent, retry, database or worker scheduling
policy was changed.

Actual local test run: Python 3.13.5 / pytest 9.0.2, 12 passed in 0.04s,
using a synthetic 8-combination catalog injected in sys.modules. Exact
helper blob b4544c619332a2cad4375f4219d77fc1e36e38e0; exact test blob
3ce166ecfd0b99ae370eeffacc3f38c93cf98698. Three additional regression
tests cover the actual planner catalog and both adapter call boundaries;
those adapter/planner tests have not yet been executed. Full integration,
actual generated illustrations, moderation quality, photo consent and
character likeness remain unverified. This is not a guarantee of child
safety or visual consistency. No paid requests, main, Neon or deployment
changes.
