"""Offline storage checks. No real provider or personal media."""
import uuid
import pytest
from test_cartoon_synthetic_adapter import context

def test_mp4_metadata_validation():
    from cartoon_synthetic_storage import validate_mp4_metadata,SyntheticAssetDenied
    valid={"streams":[{"codec_type":"video","codec_name":"h264","pix_fmt":"yuv420p","width":640,"height":360,"avg_frame_rate":"24/1","r_frame_rate":"24/1","duration":"6"}],"format":{"format_name":"mov,mp4","duration":"6"}}
    validate_mp4_metadata(valid,6)
    for invalid in ({**valid,"streams":[]},{**valid,"streams":valid["streams"]*2},{**valid,"format":{"format_name":"mp4","duration":"nan"}},{**valid,"format":{"format_name":"mp4","duration":"12"}}):
        with pytest.raises(SyntheticAssetDenied):
            validate_mp4_metadata(invalid,6)

def test_private_storage_requires_moderation_and_owner(context,monkeypatch):
    db,owner,book,rid=context
    from cartoon_reservations import reserve_cartoon_review
    from cartoon_synthetic_adapter import submit_synthetic_scene
    import cartoon_synthetic_storage as storage
    monkeypatch.setenv("ENABLE_DEV_CARTOON_SYNTHETIC_STORAGE","true")
    reserve_cartoon_review(owner,rid)
    class Adapter:
        def submit(self,clip): return "synthetic-local"
    submit_synthetic_scene(owner,rid,1,adapter=Adapter(),prompt_moderator=lambda _:True)
    # The storage test deliberately isolates ffprobe; metadata has separate tests.
    monkeypatch.setattr(storage,"validate_mp4",lambda data,seconds:None)
    import cartoon_frame_screening as screening
    monkeypatch.setattr(screening,"screen_synthetic_frames",lambda data,seconds,*,frame_moderator:12)
    data=b"synthetic fixture, not playable"
    with pytest.raises(storage.SyntheticAssetDenied):
        storage.store_synthetic_clip(owner,rid,1,data,content_moderator=lambda _:False,frame_moderator=lambda _:True)
    assert storage.read_synthetic_clip(owner,rid,1) is None
    assert storage.store_synthetic_clip(owner,rid,1,data,content_moderator=lambda _:True,frame_moderator=lambda _:True)["stored"]
    assert not storage.store_synthetic_clip(owner,rid,1,data,content_moderator=lambda _:True,frame_moderator=lambda _:True)["stored"]
    assert storage.read_synthetic_clip(owner,rid,1)==data
    with pytest.raises(storage.SyntheticAssetDenied):
        storage.read_synthetic_clip(str(uuid.uuid4()),rid,1)
    with pytest.raises(storage.SyntheticAssetDenied):
        storage.store_synthetic_clip(owner,rid,1,b"changed",content_moderator=lambda _:True,frame_moderator=lambda _:True)
    db.cancel_cartoon_review(rid,owner)
    with pytest.raises(storage.SyntheticAssetDenied):
        storage.read_synthetic_clip(owner,rid,1)
    with db.connection() as c:
        assert db.sql(c,"SELECT COUNT(*) FROM cartoon_synthetic_assets").fetchone()[0]==0

def test_storage_rejects_failed_frame_screening(context,monkeypatch):
    db,owner,book,rid=context
    from cartoon_reservations import reserve_cartoon_review
    from cartoon_synthetic_adapter import submit_synthetic_scene
    import cartoon_synthetic_storage as storage
    import cartoon_frame_screening as screening
    monkeypatch.setenv("ENABLE_DEV_CARTOON_SYNTHETIC_STORAGE","true")
    reserve_cartoon_review(owner,rid)
    class Adapter:
        def submit(self,clip): return "synthetic-local"
    submit_synthetic_scene(owner,rid,1,adapter=Adapter(),prompt_moderator=lambda _:True)
    monkeypatch.setattr(storage,"validate_mp4",lambda data,seconds:None)
    def reject(*args,**kwargs):
        raise screening.FrameScreeningDenied("Synthetic denial")
    monkeypatch.setattr(screening,"screen_synthetic_frames",reject)
    with pytest.raises(storage.SyntheticAssetDenied):
        storage.store_synthetic_clip(owner,rid,1,b"fixture",content_moderator=lambda _:pytest.fail("full review must not run"),frame_moderator=lambda _:False)
    assert storage.read_synthetic_clip(owner,rid,1) is None
