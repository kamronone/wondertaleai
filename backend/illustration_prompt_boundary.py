"""Exact membership check for the curated generic illustration prompt grammar."""
from functools import lru_cache


@lru_cache(maxsize=1)
def _allowed_prompts():
    from illustration_planning import STYLES, MASCOTS, SCENES, SAFETY
    return frozenset(
        f"{style}. Depict {mascot} {scene}. {SAFETY}"
        for style in STYLES.values()
        for mascot in MASCOTS
        for scene in SCENES
    )


def is_curated_illustration_prompt(prompt):
    return isinstance(prompt, str) and 60 <= len(prompt) <= 2500 and prompt in _allowed_prompts()
