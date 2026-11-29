"""Offline video-planning tests: no AI requests or private media."""
import uuid
import pytest
from private_cartoon_plan import plan_cartoon

@pytest.mark.parametrize("pages",[8,12,20])
@pytest.mark.parametrize("seconds",[4,6,8])
def test_video_plan_is_ordered_bounded_and_deterministic(pages,seconds):
    book=str(uuid.uuid4())
    secret="PrivateChildIdentity"
    chapters=["The hero found a map in an old tree. "+secret]*pages
    a=plan_cartoon(book,chapters,"storybook",seconds)
    b=plan_cartoon(book,chapters,"storybook",seconds)
    assert a==b
    assert a["scene_count"]==pages
    assert a["duration_seconds"]==pages*seconds
    assert [s["page_number"] for s in a["scenes"]]==list(range(1,pages+1))
    assert len({s["scene_number"] for s in a["scenes"]})==pages
    assert all(s["duration_seconds"]==seconds for s in a["scenes"])
    assert secret not in repr(a) and book not in repr(a)
    assert a["generation_started"] is False and a["video_available"] is False

@pytest.mark.parametrize("seconds",[True,0,5,100])
def test_invalid_duration(seconds):
    with pytest.raises(ValueError):
        plan_cartoon(str(uuid.uuid4()),["A gentle story."]*8,"storybook",seconds)

def test_invalid_chapters_and_style():
    for chapters,style in [(["A story."]*7,"storybook"),(["A story."]*8,"unknown")]:
        with pytest.raises(ValueError):
            plan_cartoon(str(uuid.uuid4()),chapters,style)

def test_owner_scope_and_disabled_route(monkeypatch,tmp_path):
    import importlib,json
    from fastapi import HTTPException
    monkeypatch.setenv("AUTH_SECRET","test-only-"+"x"*48)
    monkeypatch.setenv("DATABASE_URL","sqlite:///"+str(tmp_path/"cartoon.sqlite"))
    monkeypatch.setenv("APP_ENV","development")
    monkeypatch.delenv("ENABLE_DEV_CARTOON_PLAN",raising=False)
    import secure_main
    db=importlib.reload(secure_main)
    owner=str(uuid.uuid4())
    book=str(uuid.uuid4())
    # Route must be disabled even for an otherwise eligible ID.
    with pytest.raises(HTTPException) as denied:
        db.private_cartoon_plan(book,"storybook",6,owner)
    assert denied.value.status_code==404
    monkeypatch.setenv("ENABLE_DEV_CARTOON_PLAN","true")
    with pytest.raises(HTTPException) as denied:
        db.private_cartoon_plan(book,"storybook",6,owner)
    assert denied.value.status_code==404
