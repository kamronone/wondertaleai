"""Synthetic fixtures only, no real provider or private child media."""
import hashlib,time,uuid
import pytest
from test_cartoon_synthetic_adapter import context

def test_private_film_library(context,monkeypatch):
    db,owner,book,rid=context
    from cartoon_reservations import reserve_cartoon_review
    from cartoon_synthetic_adapter import submit_synthetic_scene
    import cartoon_synthetic_assembly as assembly
    import cartoon_synthetic_library as library
    from cartoon_synthetic_storage import SyntheticAssetDenied
    for flag in ("ENABLE_DEV_CARTOON_SYNTHETIC_STORAGE","ENABLE_DEV_CARTOON_SYNTHETIC_ASSEMBLY","ENABLE_DEV_CARTOON_FILM_LIBRARY"):
        monkeypatch.setenv(flag,"true")
    reserve_cartoon_review(owner,rid)
    class Adapter:
        def submit(self,clip): return "synthetic-local"
    expiry=int(time.time())+1800
    for page in range(1,9):
        submit_synthetic_scene(owner,rid,page,adapter=Adapter(),prompt_moderator=lambda _:True)
        data=f"synthetic-{page}".encode()
        with db.connection() as c:
            db.sql(c,"INSERT INTO cartoon_synthetic_assets(job_id,page_number,video_bytes,sha256,byte_count,expires_at) VALUES(?,?,?,?,?,?)",(rid,page,data,hashlib.sha256(data).hexdigest(),len(data),expiry))
            c.commit()
    film=b"0000ftyp-synthetic"
    monkeypatch.setattr(assembly,"_assemble",lambda clips,seconds:film)
    with pytest.raises(SyntheticAssetDenied):
        library.assemble_and_store_film(owner,rid,film_moderator=lambda _:False)
    assert library.list_films(owner)==[]
    assert library.assemble_and_store_film(owner,rid,film_moderator=lambda _:True)=={"stored":True,"expires_at":expiry,"synthetic":True}
    assert library.list_films(owner)[0]["expires_at"]==expiry
    assert library.read_film(owner,rid)==film
    other=str(uuid.uuid4())
    assert library.list_films(other)==[]
    with pytest.raises(Exception):
        library.read_film(other,rid)
    db.cancel_cartoon_review(rid,owner)
    assert library.list_films(owner)==[]
    with pytest.raises(SyntheticAssetDenied):
        library.read_film(owner,rid)
