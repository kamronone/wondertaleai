import importlib,json,uuid
import pytest

def test_local_reservation_is_atomic_and_never_refunded(monkeypatch,tmp_path):
    for key,value in {"APP_ENV":"development","AUTH_SECRET":"test-only-"+"x"*48,
                      "DATABASE_URL":"sqlite:///"+str(tmp_path/"reserve.sqlite"),
                      "ENABLE_DEV_CARTOON_PLAN":"true","ENABLE_DEV_CARTOON_REVIEW":"true",
                      "ENABLE_DEV_CARTOON_RESERVATIONS":"true","CARTOON_EMERGENCY_STOP":"false",
                      "CARTOON_ESTIMATE_MICRO_USD_PER_SECOND":"10000",
                      "CARTOON_ESTIMATE_MAX_JOB_MICRO_USD":"1000000",
                      "CARTOON_DAILY_GLOBAL_MICRO_USD":"1000000",
                      "CARTOON_DAILY_PARENT_MICRO_USD":"600000"}.items():
        monkeypatch.setenv(key,value)
    import secure_main
    db=importlib.reload(secure_main)
    from cartoon_reservations import reserve_cartoon_review, CartoonReservationDenied
    owner,other,book=map(str,(uuid.uuid4(),uuid.uuid4(),uuid.uuid4()))
    with db.connection() as c:
        for parent in (owner,other):
            db.sql(c,"INSERT INTO parents(id,email,password_hash,created_at) VALUES(?,?,?,?)",(parent,parent+"@example.com","unused","2026-11-29"))
        story=json.dumps({"pages":[{"number":i,"text":"A kind fox follows a path."} for i in range(1,9)]})
        db.sql(c,"INSERT INTO books(id,owner_id,title,child_name,age,story,created_at) VALUES(?,?,?,?,?,?,?)",(book,owner,"Story","Alex",7,story,"2026-11-29"))
        c.commit()
    job=db.prepare_cartoon_review(db.CartoonReviewRequest(book_id=book),owner)
    rid=job["id"]
    with pytest.raises(CartoonReservationDenied):
        reserve_cartoon_review(other,rid)
    first=reserve_cartoon_review(owner,rid)
    assert first["created"] and first["reserved_micro_usd"]==480000
    assert not first["provider_called"]
    assert reserve_cartoon_review(owner,rid)["created"] is False
    assert db.list_cartoon_review(owner)[0]["reserved_micro_usd"]==480000
    second=db.prepare_cartoon_review(db.CartoonReviewRequest(book_id=book,clip_seconds=4),owner)
    with pytest.raises(CartoonReservationDenied):
        reserve_cartoon_review(owner,second["id"])
    with db.connection() as c:
        assert db.sql(c,"SELECT reserved_micro_usd FROM cartoon_daily_reserved").fetchone()[0]==480000
    db.cancel_cartoon_review(rid,owner)
    with pytest.raises(CartoonReservationDenied):
        reserve_cartoon_review(owner,rid)
    db.delete_book(book,owner)
    with db.connection() as c:
        assert db.sql(c,"SELECT reserved_micro_usd FROM cartoon_daily_reserved").fetchone()[0]==480000
        assert db.sql(c,"SELECT COUNT(*) FROM cartoon_review_reservations").fetchone()[0]==0
