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
