"""Synthetic local assembly tests; no provider or personal data."""
import hashlib
import time
import uuid
import pytest
from test_cartoon_synthetic_adapter import context

def test_complete_ordered_set_and_independent_review(context,monkeypatch):
    db,owner,book,rid=context
    import cartoon_synthetic_assembly as assembly
    from cartoon_synthetic_adapter import submit_synthetic_scene
    from cartoon_reservations import reserve_cartoon_review
    from cartoon_synthetic_storage import SyntheticAssetDenied
    monkeypatch.setenv("ENABLE_DEV_CARTOON_SYNTHETIC_STORAGE","true")
    monkeypatch.setenv("ENABLE_DEV_CARTOON_SYNTHETIC_ASSEMBLY","true")
    reserve_cartoon_review(owner,rid)
    class Adapter:
        def submit(self,clip): return "synthetic-local"
    for page in range(1,9):
        submit_synthetic_scene(owner,rid,page,adapter=Adapter(),prompt_moderator=lambda _:True)
    def insert(page):
        data=f"synthetic-{page}".encode()
        with db.connection() as c:
            db.sql(c,"INSERT INTO cartoon_synthetic_assets(job_id,page_number,video_bytes,sha256,byte_count,expires_at) VALUES(?,?,?,?,?,?)",(rid,page,data,hashlib.sha256(data).hexdigest(),len(data),int(time.time())+3600))
            c.commit()
    for page in range(8,1,-1):
        insert(page)
    with pytest.raises(SyntheticAssetDenied):
        assembly.assemble_synthetic_film(owner,rid,film_moderator=lambda _:True)
    insert(1)
    def render(clips,seconds):
        assert clips==tuple(f"synthetic-{i}".encode() for i in range(1,9))
        assert seconds==6
        return b"assembled-synthetic-fixture"
    monkeypatch.setattr(assembly,"_assemble",render)
    with pytest.raises(SyntheticAssetDenied):
        assembly.assemble_synthetic_film(str(uuid.uuid4()),rid,film_moderator=lambda _:True)
    with pytest.raises(SyntheticAssetDenied):
        assembly.assemble_synthetic_film(owner,rid,film_moderator=lambda _:False)
    assert assembly.assemble_synthetic_film(owner,rid,film_moderator=lambda _:True)==b"assembled-synthetic-fixture"
    def cancel(data):
        db.cancel_cartoon_review(rid,owner)
        return True
    with pytest.raises(SyntheticAssetDenied):
        assembly.assemble_synthetic_film(owner,rid,film_moderator=cancel)

def test_assembly_disabled_by_default(context,monkeypatch):
    _,owner,_,rid=context
    import cartoon_synthetic_assembly as assembly
    from cartoon_synthetic_storage import SyntheticAssetDenied
    monkeypatch.setenv("ENABLE_DEV_CARTOON_SYNTHETIC_STORAGE","true")
    monkeypatch.delenv("ENABLE_DEV_CARTOON_SYNTHETIC_ASSEMBLY",raising=False)
    with pytest.raises(SyntheticAssetDenied):
        assembly.assemble_synthetic_film(owner,rid,film_moderator=lambda _:True)


def test_real_ffmpeg_assembles_silent_scenes(context, monkeypatch, tmp_path):
    """Real encoder/decoder on generated solid colors, never a provider."""
    import json
    import shutil
    import subprocess
    import cartoon_synthetic_assembly as assembly
    import cartoon_synthetic_storage as storage

    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        pytest.fail("FFmpeg and FFprobe are required for the cartoon release check")
    monkeypatch.setenv("ENABLE_DEV_CARTOON_SYNTHETIC_STORAGE", "true")
    monkeypatch.setenv("ENABLE_DEV_CARTOON_SYNTHETIC_ASSEMBLY", "true")
    clips = []
    for index, color in enumerate(("red", "blue")):
        path = tmp_path / f"source-{index}.mp4"
        subprocess.run([ffmpeg, "-nostdin", "-v", "error", "-f", "lavfi",
                        "-i", f"color=c={color}:s=320x240:r=24:d=4",
                        "-an", "-c:v", "libx264", "-threads", "1",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                        str(path)], check=True, timeout=30)
        data = path.read_bytes()
        storage.validate_mp4(data, 4)
        clips.append(data)
    film = assembly._assemble(tuple(clips), 4)
    output = tmp_path / "combined.mp4"
    output.write_bytes(film)
    meta = json.loads(subprocess.check_output([
        ffprobe, "-v", "error", "-show_streams", "-show_format",
        "-of", "json", str(output)], timeout=15))
    storage.validate_mp4_metadata(meta, 8)
    assert len(meta["streams"]) == 1
    assert (meta["streams"][0]["width"], meta["streams"][0]["height"]) == (640, 360)
    # Sample the center pixel at the midpoint of each scene to verify order.
    for second, expected in ((2, 0), (6, 2)):
        pixel = subprocess.check_output([
            ffmpeg, "-nostdin", "-v", "error", "-ss", str(second),
            "-i", str(output), "-frames:v", "1", "-vf", "crop=2:2:320:180",
            "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], timeout=15)
        assert len(pixel) == 12
        assert pixel[expected] > 180
        assert all(pixel[i] < 80 for i in range(3) if i != expected)


@pytest.mark.parametrize("change",["cancel","expire","replace"])
def test_changed_scene_set_during_assembly_never_reaches_review(context,monkeypatch,change):
    db,owner,book,rid=context
    import cartoon_synthetic_assembly as assembly
    from cartoon_synthetic_adapter import submit_synthetic_scene
    from cartoon_reservations import reserve_cartoon_review
    from cartoon_synthetic_storage import SyntheticAssetDenied
    monkeypatch.setenv("ENABLE_DEV_CARTOON_SYNTHETIC_STORAGE","true")
    monkeypatch.setenv("ENABLE_DEV_CARTOON_SYNTHETIC_ASSEMBLY","true")
    reserve_cartoon_review(owner,rid)
    class Adapter:
        def submit(self,clip):
            return "synthetic-local"
    for page in range(1,9):
        submit_synthetic_scene(owner,rid,page,adapter=Adapter(),prompt_moderator=lambda _:True)
    with db.connection() as c:
        for page in range(1,9):
            data=f"synthetic-{page}".encode()
            db.sql(c,"INSERT INTO cartoon_synthetic_assets(job_id,page_number,video_bytes,sha256,byte_count,expires_at) VALUES(?,?,?,?,?,?)",
                   (rid,page,data,hashlib.sha256(data).hexdigest(),len(data),int(time.time())+3600))
        c.commit()
    def render(clips,seconds):
        if change=="cancel":
            db.cancel_cartoon_review(rid,owner)
        else:
            with db.connection() as c:
                if change=="expire":
                    db.sql(c,"UPDATE cartoon_synthetic_assets SET expires_at=? WHERE job_id=? AND page_number=1",
                           (int(time.time())-1,rid))
                else:
                    data=b"changed-synthetic-scene"
                    db.sql(c,"UPDATE cartoon_synthetic_assets SET video_bytes=?,sha256=?,byte_count=? WHERE job_id=? AND page_number=1",
                           (data,hashlib.sha256(data).hexdigest(),len(data),rid))
                c.commit()
        return b"assembled-synthetic-fixture"
    monkeypatch.setattr(assembly,"_assemble",render)
    reviews=[]
    with pytest.raises(SyntheticAssetDenied):
        assembly.assemble_synthetic_film(owner,rid,film_moderator=lambda data:reviews.append(data) or True)
    assert reviews==[]
