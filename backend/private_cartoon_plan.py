"""Provider-neutral, privacy-first video scene planning.

Produces curated fictional scenes, not video. No provider, account data,
photo, raw chapter text, audio, or automatic generation.
"""
from dataclasses import dataclass
import hashlib
import json
from illustration_planning import plan_story_illustrations, SCENES

PLAN_VERSION = "cartoon-plan-v1"
CLIP_SECONDS = (4, 6, 8)

@dataclass(frozen=True)
class VideoScene:
    page_number: int
    scene_number: int
    duration_seconds: int
    prompt: str

def plan_cartoon(book_id: str, chapters: list[str], style: str, duration_seconds: int=6) -> dict:
    if type(duration_seconds) is not int or duration_seconds not in CLIP_SECONDS:
        raise ValueError("Unsupported clip duration")
    briefs = plan_story_illustrations(book_id, chapters, style)
    scenes = tuple(VideoScene(
        page_number=b.page_number,
        scene_number=SCENES.index(b.scene)+1,
        duration_seconds=duration_seconds,
        prompt=b.prompt + " Gentle continuous motion, steady camera, one coherent shot. "
        "Preserve the same fictional character, clothing and palette. "
        "No flashing lights, rapid cuts, realistic child likeness, dialogue, text or logos."
    ) for b in briefs)
    canonical=json.dumps([PLAN_VERSION, style, [
        [s.page_number,s.scene_number,s.duration_seconds,s.prompt] for s in scenes
    ]],ensure_ascii=True,separators=(",",":"))
    return {
        "version": PLAN_VERSION,
        "style": style,
        "scene_count": len(scenes),
        "duration_seconds": len(scenes)*duration_seconds,
        "fingerprint": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "scenes": [{"page_number":s.page_number,"scene_number":s.scene_number,
                    "duration_seconds":s.duration_seconds,"prompt":s.prompt} for s in scenes],
        "generation_started": False,
        "video_available": False,
    }
