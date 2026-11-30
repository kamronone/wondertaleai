"""Bounded metadata checks for local silent H.264 video."""
from fractions import Fraction
import math
import re


def validate_video_metadata(metadata, seconds):
    if type(seconds) is not int or not 1 <= seconds <= 160:
        raise ValueError("Invalid target duration")
    try:
        streams = metadata["streams"]
        if not isinstance(streams, list) or len(streams) != 1:
            raise ValueError
        video = streams[0]
        if (video["codec_type"], video["codec_name"], video["pix_fmt"]) != ("video", "h264", "yuv420p"):
            raise ValueError
        width, height = video["width"], video["height"]
        if (type(width) is not int or type(height) is not int
                or not 2 <= min(width, height) <= 720 or max(width, height) > 1280
                or width % 2 or height % 2):
            raise ValueError
        for key in ("avg_frame_rate", "r_frame_rate"):
            raw = video[key]
            if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{1,10}/[0-9]{1,10}", raw):
                raise ValueError
            rate = Fraction(raw)
            if not 1 <= rate <= 60:
                raise ValueError
        fmt = metadata["format"]
        if "mp4" not in fmt["format_name"].split(","):
            raise ValueError
        for raw in (fmt["duration"], video["duration"]):
            if isinstance(raw, bool):
                raise ValueError
            duration = float(raw)
            if not math.isfinite(duration) or duration <= 0 or abs(duration - seconds) > 0.5:
                raise ValueError
    except (ValueError, TypeError, KeyError, IndexError, OverflowError, ZeroDivisionError):
        raise ValueError("Unsupported silent MP4") from None
