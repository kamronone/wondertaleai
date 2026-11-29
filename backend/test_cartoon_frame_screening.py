import pytest
from io import BytesIO
from PIL import Image
import cartoon_frame_screening as screening

@pytest.fixture
def enabled(monkeypatch):
    monkeypatch.setenv("APP_ENV","development")
    monkeypatch.setenv("ENABLE_DEV_CARTOON_FRAME_SCREENING","true")
    monkeypatch.setenv("CARTOON_EMERGENCY_STOP","false")
    frame=BytesIO()
    Image.new("RGB",(64,64),"white").save(frame,format="PNG")
    png=screening._normalize_frame(frame.getvalue())
    monkeypatch.setattr(screening,"_extract",lambda data,seconds:(png,)*(seconds*2))
    return b"0000ftyp0000",png

def test_every_sample_requires_explicit_approval(enabled):
    data,png=enabled
    reviewed=[]
    def approve(frame):
        reviewed.append(frame)
        return True
    assert screening.screen_synthetic_frames(data,6,frame_moderator=approve)==12
    assert reviewed==[png]*12

@pytest.mark.parametrize("decision",[False,None,1,"true"])
def test_uncertain_frame_fails_closed(enabled,decision):
    data,_=enabled
    with pytest.raises(screening.FrameScreeningDenied):
        screening.screen_synthetic_frames(data,4,frame_moderator=lambda _:decision)

def test_missing_frames_and_disabled_gate(enabled,monkeypatch):
    data,png=enabled
    monkeypatch.setattr(screening,"_extract",lambda *_:(png,))
    with pytest.raises(screening.FrameScreeningDenied):
        screening.screen_synthetic_frames(data,4,frame_moderator=lambda _:True)
    monkeypatch.delenv("ENABLE_DEV_CARTOON_FRAME_SCREENING")
    with pytest.raises(screening.FrameScreeningDenied):
        screening.screen_synthetic_frames(data,4,frame_moderator=lambda _:True)
