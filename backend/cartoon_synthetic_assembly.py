"""Internal, synthetic-only silent MP4 assembly.

No provider, HTTP route, permanent output file or public URL. Every input
must be an unexpired, previously screened scene in the same owned review.
The returned bytes are for trusted local operator testing only.
"""
import hashlib
import hmac
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from typing import Callable

import secure_main as db
import cartoon_synthetic_storage as storage
from cartoon_synthetic_adapter import _lock

MAX_OUTPUT_BYTES=64*1024*1024
WIDTH=640
HEIGHT=360
FPS=24

def _gate():
    storage._gate()
    if os.getenv("ENABLE_DEV_CARTOON_SYNTHETIC_ASSEMBLY","").lower()!="true":
        raise storage.SyntheticAssetDenied("Local assembly disabled")

def _snapshot(owner,job_id):
    """Read all scenes consistently, validating ownership, plan and integrity."""
    _gate()
    with db.connection() as c:
        _lock(c,owner)
        return _snapshot_locked(c,owner,job_id)

def _snapshot_locked(c,owner,job_id):
    _gate()
    first=storage._context(c,owner,job_id,1)
    seconds,count=first[3],first[4]
    now=int(time.time())
    rows=db.sql(c,"SELECT page_number,video_bytes,sha256,byte_count,expires_at FROM cartoon_synthetic_assets WHERE job_id=? AND expires_at>? ORDER BY page_number",(job_id,now)).fetchall()
    if [r[0] for r in rows]!=list(range(1,count+1)):
        raise storage.SyntheticAssetDenied("Complete scene set required")
    clips=[]
    identity=[]
    for page,raw,digest,length,expires in rows:
        ctx=storage._context(c,owner,job_id,page)
        data=bytes(raw)
        if ctx[:5]!=first[:5] or not 0<len(data)==length<=storage.MAX_BYTES or not hmac.compare_digest(hashlib.sha256(data).hexdigest(),digest):
            raise storage.SyntheticAssetDenied("Scene integrity mismatch")
        clips.append(data)
        identity.append((page,ctx[5],digest,int(expires)))
    if sum(map(len,clips))>storage.MAX_OWNER_BYTES:
        raise storage.SyntheticAssetDenied("Input size exceeded")
    return (first[:5],tuple(identity)),tuple(clips),seconds


def _assemble(clips,seconds):
    ffmpeg=shutil.which("ffmpeg")
    probe=shutil.which("ffprobe")
    if not ffmpeg or not probe:
        raise storage.SyntheticAssetDenied("Local FFmpeg/FFprobe unavailable")
    deadline=time.monotonic()+180
    def run(args,*,capture=False):
        remaining=deadline-time.monotonic()
        if remaining<=0:
            raise storage.SyntheticAssetDenied("Assembly time exceeded")
        return subprocess.run(args,stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,timeout=min(30,remaining),check=True)
    try:
        with tempfile.TemporaryDirectory(prefix="wondertale-assembly-") as directory:
            root=Path(directory)
            normalized=[]
            for i,data in enumerate(clips,1):
                _gate()
                src=root/f"input-{i:02d}.mp4"
                dst=root/f"scene-{i:02d}.mp4"
                src.write_bytes(data)
                # Fixed geometry and timeline. Pad short clips by freezing the
                # final frame, never by repeating the narration or a scene.
                run([ffmpeg,"-nostdin","-v","error","-xerror","-protocol_whitelist","file",
                    "-f","mov","-threads","1","-i",str(src),"-map","0:v:0",
                    "-an","-sn","-dn","-map_metadata","-1","-map_chapters","-1",
                    "-filter_threads","1","-vf",
                    "scale=640:360:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=640:360:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=24,tpad=stop_mode=clone:stop_duration=1",
                    "-t",str(seconds),"-c:v","libx264","-threads","1","-pix_fmt","yuv420p",
                    "-preset","fast","-crf","24","-maxrate","1500k","-bufsize","3000k",
                    "-video_track_timescale","24000","-fs",str(storage.MAX_BYTES+1),
                    "-movflags","+faststart",str(dst)])
                if not 0<dst.stat().st_size<=storage.MAX_BYTES:
                    raise storage.SyntheticAssetDenied("Normalized clip size exceeded")
                storage.validate_mp4(dst.read_bytes(),seconds)
                normalized.append(dst.name)
                src.unlink()
            manifest=root/"scenes.txt"
            manifest.write_text("".join("file '"+name+"'\n" for name in normalized),encoding="ascii")
            output=root/"film.mp4"
            run([ffmpeg,"-nostdin","-v","error","-xerror","-protocol_whitelist","file",
                "-f","concat","-safe","1","-i",str(manifest),"-map","0:v:0",
                "-an","-sn","-dn","-map_metadata","-1","-map_chapters","-1","-c:v","copy",
                "-fs",str(MAX_OUTPUT_BYTES+1),"-movflags","+faststart",str(output)])
            if not 12<=output.stat().st_size<=MAX_OUTPUT_BYTES:
                raise storage.SyntheticAssetDenied("Film size exceeded")
            meta=run([probe,"-v","error","-protocol_whitelist","file","-f","mov",
                "-show_entries","stream=codec_type,codec_name,pix_fmt,width,height,avg_frame_rate,r_frame_rate,duration:format=format_name,duration",
                "-of","json",str(output)],capture=True)
            if len(meta.stdout)>65536:
                raise storage.SyntheticAssetDenied("Invalid film metadata")
            info=json.loads(meta.stdout)
            storage.validate_mp4_metadata(info,len(clips)*seconds)
            stream=info["streams"][0]
            if (stream["width"],stream["height"])!=(WIDTH,HEIGHT):
                raise storage.SyntheticAssetDenied("Unexpected film geometry")
            film=output.read_bytes()
            if film[4:8]!=b"ftyp":
                raise storage.SyntheticAssetDenied("Invalid film container")
            return film
    except (OSError,subprocess.SubprocessError,ValueError,KeyError,IndexError):
        raise storage.SyntheticAssetDenied("Local film assembly failed") from None

def assemble_synthetic_film(owner,job_id,*,film_moderator:Callable[[bytes],bool]):
    """Assemble ordered silent clips, independently review output, recheck input.

    Does not store or publish the film. An expired/revoked scene invalidates
    the entire output. Full-clip review is required even after scene review.
    """
    _gate()
    owner,job_id=storage._ids(owner,job_id,1)
    if not callable(film_moderator):
        raise storage.SyntheticAssetDenied("Full film review required")
    before,clips,seconds=_snapshot(owner,job_id)
    film=_assemble(clips,seconds)
    # Assembly can take minutes. Recheck the complete owned scene set
    # before exposing the film to an independent review callback.
    current,_,_=_snapshot(owner,job_id)
    if current!=before:
        raise storage.SyntheticAssetDenied("Scene set changed during assembly")
    if film_moderator(film) is not True:
        raise storage.SyntheticAssetDenied("Full film review denied")
    after,_,_=_snapshot(owner,job_id)
    if after!=before:
        raise storage.SyntheticAssetDenied("Scene set changed")
    return film
