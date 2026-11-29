"""Local frame sampling for synthetic silent MP4 clips.

No network, provider client, account identifiers or child media.
Sampling is an additional screening measure, not a complete safety verdict.
A separate full-clip review remains mandatory in the storage layer.
"""
from io import BytesIO
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
from typing import Callable

from PIL import Image

MAX_BYTES=8*1024*1024
MAX_FRAME_BYTES=512*1024
SAMPLE_FPS=2

class FrameScreeningDenied(RuntimeError):
    pass

def _gate():
    if (os.getenv("APP_ENV","").lower()!="development"
            or os.getenv("ENABLE_DEV_CARTOON_FRAME_SCREENING","").lower()!="true"
            or os.getenv("CARTOON_EMERGENCY_STOP","true").lower()!="false"):
        raise FrameScreeningDenied("Local frame screening disabled")

def _normalize_frame(data):
    if type(data) is not bytes or not 0<len(data)<=MAX_FRAME_BYTES:
        raise FrameScreeningDenied("Invalid frame size")
    try:
        with Image.open(BytesIO(data)) as im:
            if im.format!="PNG" or not 1<=im.width<=384 or not 1<=im.height<=384 or getattr(im,"n_frames",1)!=1:
                raise ValueError("Invalid frame format")
            clean=im.convert("RGB")
            result=BytesIO()
            clean.save(result,format="PNG")
        png=result.getvalue()
        if len(png)>MAX_FRAME_BYTES:
            raise ValueError("Frame too large")
        return png
    except (OSError,ValueError,Image.DecompressionBombError):
        raise FrameScreeningDenied("Invalid frame") from None

def _extract(data,seconds):
    executable=shutil.which("ffmpeg")
    if not executable:
        raise FrameScreeningDenied("Local ffmpeg unavailable")
    expected=seconds*SAMPLE_FPS
    try:
        with tempfile.TemporaryDirectory(prefix="wondertale-frames-") as directory:
            root=Path(directory)
            source=root/"clip.mp4"
            source.write_bytes(data)
            subprocess.run([executable,"-nostdin","-v","error","-xerror",
                "-protocol_whitelist","file","-f","mov","-threads","1",
                "-i",str(source),"-map","0:v:0","-an","-sn","-dn",
                "-filter_threads","1","-vf","fps=2,scale=384:384:force_original_aspect_ratio=decrease",
                "-frames:v",str(expected+1),"-threads","1","-f","image2",
                str(root/"frame-%03d.png")],
                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                timeout=20,check=True)
            paths=sorted(root.glob("frame-*.png"))
            # Duration validation allows half a second of encoder tolerance.
            if not expected-1<=len(paths)<=expected+1:
                raise FrameScreeningDenied("Incomplete frame sequence")
            if [p.name for p in paths]!=[f"frame-{i:03d}.png" for i in range(1,len(paths)+1)]:
                raise FrameScreeningDenied("Invalid frame sequence")
            frames=[]
            for path in paths:
                if not 0<path.stat().st_size<=MAX_FRAME_BYTES:
                    raise FrameScreeningDenied("Invalid frame size")
                frames.append(_normalize_frame(path.read_bytes()))
            return tuple(frames)
    except (OSError,subprocess.SubprocessError):
        raise FrameScreeningDenied("Frame decoding failed") from None

def screen_synthetic_frames(data:bytes,seconds:int,*,frame_moderator:Callable[[bytes],bool])->int:
    _gate()
    if (type(data) is not bytes or not 12<=len(data)<=MAX_BYTES or data[4:8]!=b"ftyp"
            or type(seconds) is not int or seconds not in (4,6,8) or not callable(frame_moderator)):
        raise FrameScreeningDenied("Invalid screening input")
    frames=_extract(data,seconds)
    if not seconds*SAMPLE_FPS-1<=len(frames)<=seconds*SAMPLE_FPS+1:
        raise FrameScreeningDenied("Incomplete frame sequence")
    for frame in frames:
        _gate()
        try:
            approved=frame_moderator(frame)
        except Exception:
            raise FrameScreeningDenied("Frame review unavailable") from None
        if approved is not True:
            raise FrameScreeningDenied("Frame review denied")
    _gate()
    return len(frames)
