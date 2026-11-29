"""No external provider calls; use in-memory synthetic adapter only."""
import importlib,json,uuid
import pytest

@pytest.fixture
def context(monkeypatch,tmp_path):
    for key,value in {"APP_ENV":"development","AUTH_SECRET":"test-only-"+"x"*48,
        "DATABASE_URL":"sqlite:///"+str(tmp_path/"video.sqlite"),
        "ENABLE_DEV_CARTOON_PLAN":"true","ENABLE_DEV_CARTOON_REVIEW":"true",
        "ENABLE_DEV_CARTOON_RESERVATIONS":"true","ENABLE_DEV_CARTOON_SYNTHETIC_ADAPTER":"true",
        "CARTOON_EMERGENCY_STOP":"false","CARTOON_ESTIMATE_MICRO_USD_PER_SECOND":"10000",
        "CARTOON_ESTIMATE_MAX_JOB_MICRO_USD":"1000000","CARTOON_DAILY_GLOBAL_MICRO_USD":"1000000",
        "CARTOON_DAILY_PARENT_MICRO_USD":"600000"}.items():
        monkeypatch.setenv(key,value)
    import secure_main
    db=importlib.reload(secure_main)
    owner,book=str(uuid.uuid4()),str(uuid.uuid4())
    with db.connection() as c:
        db.sql(c,"INSERT INTO parents(id,email,password_hash,created_at) VALUES(?,?,?,?)",(owner,"synthetic@example.com","unused","2026-11-29"))
        story=json.dumps({"pages":[{"number":i,"text":"A kind fox walks with PrivateChildIdentity."} for i in range(1,9)]})
        db.sql(c,"INSERT INTO books(id,owner_id,title,child_name,age,story,created_at) VALUES(?,?,?,?,?,?,?)",(book,owner,"Story","PrivateChildIdentity",7,story,"2026-11-29"))
        c.commit()
    job=db.prepare_cartoon_review(db.CartoonReviewRequest(book_id=book),owner)
    return db,owner,book,job["id"]

def test_one_attempt_and_no_private_payload(context):
    db,owner,book,rid=context
    from cartoon_reservations import reserve_cartoon_review
    from cartoon_synthetic_adapter import submit_synthetic_scene,CartoonSubmissionDenied
    class Adapter:
        calls=[]
        def submit(self,clip):
            self.calls.append(clip)
            assert "PrivateChildIdentity" not in repr(clip)
            assert owner not in repr(clip) and book not in repr(clip)
            return "synthetic-receipt"
    adapter=Adapter()
    def run(page=1,moderator=lambda _:True):
        return submit_synthetic_scene(owner,rid,page,adapter=adapter,prompt_moderator=moderator)
    with pytest.raises(CartoonSubmissionDenied): run()
    reserve_cartoon_review(owner,rid)
    with pytest.raises(CartoonSubmissionDenied): run(moderator=lambda _:False)
    assert not adapter.calls
    assert run()=={"state":"submitted","page_number":1,"synthetic":True,"video_available":False}
    with pytest.raises(CartoonSubmissionDenied): run()
    assert len(adapter.calls)==1
    assert adapter.calls[0].seconds==6

def test_uncertain_submission_is_never_retried(context):
    db,owner,_,rid=context
    from cartoon_reservations import reserve_cartoon_review
    from cartoon_synthetic_adapter import submit_synthetic_scene,CartoonSubmissionDenied
    reserve_cartoon_review(owner,rid)
    class Adapter:
        calls=0
        def submit(self,clip):
            self.calls+=1
            raise TimeoutError("Synthetic uncertain response")
    adapter=Adapter()
    def run():
        return submit_synthetic_scene(owner,rid,1,adapter=adapter,prompt_moderator=lambda _:True)
    with pytest.raises(TimeoutError): run()
    with pytest.raises(CartoonSubmissionDenied): run()
    assert adapter.calls==1
    with db.connection() as c:
        assert db.sql(c,"SELECT state FROM cartoon_scene_attempts WHERE job_id=?",(rid,)).fetchone()[0]=="needs_review"
