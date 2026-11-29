"""Mock HTTP responses only. No Google credentials, paid requests or personal data."""
import importlib
import pytest

@pytest.fixture
def pilot(monkeypatch,tmp_path):
    for key,value in {"APP_ENV":"development","AUTH_SECRET":"test-only-"+"x"*48,
        "DATABASE_URL":"sqlite:///"+str(tmp_path/"veo.sqlite"),
        "ENABLE_DEV_VEO_PAID_PILOT":"true","CARTOON_EMERGENCY_STOP":"false",
        "VEO_PRIVATE_BUCKET_VERIFIED":"true","VEO_PILOT_PROJECT":"wondertale-test",
        "VEO_PILOT_PRIVATE_BUCKET":"wondertale-test-private",
        "VEO_PILOT_ACCESS_TOKEN":"mock-only","VEO_PILOT_APPROVED_MICRO_USD_PER_SECOND":"80000",
        "VEO_PILOT_MAX_MICRO_USD":"320000"}.items():
        monkeypatch.setenv(key,value)
    import secure_main
    importlib.reload(secure_main)
    import cartoon_veo_pilot as module
    return module

def test_one_attempt_and_explicit_status_only(pilot,monkeypatch):
    calls=[]
    name=pilot._resource("wondertale-test")+"/operations/mock-operation"
    def post(project,token,method,payload):
        calls.append(method)
        if method=="predictLongRunning":
            assert payload["instances"]==[{"prompt":pilot.PROMPT}]
            assert payload["parameters"]["durationSeconds"]==4
            assert payload["parameters"]["sampleCount"]==1
            assert payload["parameters"]["generateAudio"] is False
            assert payload["parameters"]["personGeneration"]=="disallow"
        else:
            assert payload=={"operationName":name}
        return {"name":name,"done":False}
    monkeypatch.setattr(pilot,"_post",post)
    with pytest.raises(pilot.VeoPilotDenied):
        pilot.submit_once(approval="")
    assert pilot.submit_once(approval=pilot.APPROVAL)["reserved_micro_usd"]==320000
    with pytest.raises(pilot.VeoPilotDenied):
        pilot.submit_once(approval=pilot.APPROVAL)
    assert pilot.check_once()=={"state":"processing","video_available":False}
    assert calls==["predictLongRunning","fetchPredictOperation"]

def test_uncertain_claim_is_never_retried(pilot,monkeypatch):
    calls=[]
    def fail(*args):
        calls.append(1)
        raise pilot.VeoPilotDenied("Mock timeout")
    monkeypatch.setattr(pilot,"_post",fail)
    for _ in range(2):
        with pytest.raises(pilot.VeoPilotDenied):
            pilot.submit_once(approval=pilot.APPROVAL)
    assert calls==[1]

def test_invalid_budget_or_disabled_pilot_never_calls_provider(pilot,monkeypatch):
    monkeypatch.setattr(pilot,"_post",lambda *args:pytest.fail("Unexpected HTTP"))
    monkeypatch.setenv("VEO_PILOT_MAX_MICRO_USD","100")
    with pytest.raises(pilot.VeoPilotDenied):
        pilot.submit_once(approval=pilot.APPROVAL)
    monkeypatch.setenv("ENABLE_DEV_VEO_PAID_PILOT","false")
    with pytest.raises(pilot.VeoPilotDenied):
        pilot.submit_once(approval=pilot.APPROVAL)
