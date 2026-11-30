"""Mock-only provider and GCS retrieval tests."""
import base64
import hashlib
import json
import pytest
from test_cartoon_veo_pilot import pilot

def test_retrieve_reviewed_clip(pilot,monkeypatch):
    import cartoon_veo_result as result
    monkeypatch.setenv("ENABLE_DEV_VEO_RESULT_IMPORT","true")
    project="wondertale-test"
    bucket="wondertale-test-private"
    operation=pilot._resource(project)+"/operations/mock-operation"
    monkeypatch.setattr(pilot,"_post",lambda *args:{"name":operation})
    pilot.submit_once(approval=pilot.APPROVAL)
    attempt,_=result._claim(project)
    name=f"wondertale-fictional-pilot/{attempt}/output/sample_0.mp4"
    done={"name":operation,"done":True,"response":{"@type":"type.googleapis.com/cloud.ai.large_models.vision.GenerateVideoResponse","raiMediaFilteredCount":0,"videos":[{"gcsUri":f"gs://{bucket}/{name}","mimeType":"video/mp4"}]}}
    monkeypatch.setattr(pilot,"_post",lambda p,t,m,b:done)
    data=b"0000ftyp-mocked-video"
    meta={"bucket":bucket,"name":name,"contentType":"video/mp4","size":str(len(data)),"generation":"12345","md5Hash":base64.b64encode(hashlib.md5(data).digest()).decode()}
    calls=[]
    def get(b,n,t,params,limit):
        assert (b,n)==(bucket,name)
        calls.append(params)
        if params["alt"]=="json":
            return json.dumps(meta).encode()
        assert params=={"alt":"media","generation":"12345","ifGenerationMatch":"12345"}
        assert limit==len(data)
        return data
    monkeypatch.setattr(result,"_get",get)
    monkeypatch.setattr(result,"validate_mp4",lambda b,s:None)
    monkeypatch.setattr(result,"screen_synthetic_frames",lambda b,s,frame_moderator:8)
    with pytest.raises(pilot.VeoPilotDenied):
        result.retrieve_reviewed_clip(frame_moderator=lambda _:True,clip_moderator=lambda _:False)
    assert result.retrieve_reviewed_clip(frame_moderator=lambda _:True,clip_moderator=lambda _:True)==data
    assert len(calls)==4
    meta["md5Hash"]=base64.b64encode(b"x"*16).decode()
    with pytest.raises(pilot.VeoPilotDenied):
        result.retrieve_reviewed_clip(frame_moderator=lambda _:True,clip_moderator=lambda _:True)

def test_reject_untrusted_result(pilot,monkeypatch):
    import cartoon_veo_result as result
    operation=pilot._resource("wondertale-test")+"/operations/mock"
    bucket="wondertale-test-private"
    attempt="11111111-1111-4111-8111-111111111111"
    prefix=f"gs://{bucket}/wondertale-fictional-pilot/{attempt}/"
    def reply(uri,count=0):
        return {"name":operation,"done":True,"response":{"@type":"type.googleapis.com/cloud.ai.large_models.vision.GenerateVideoResponse","raiMediaFilteredCount":count,"videos":[{"gcsUri":uri,"mimeType":"video/mp4"}]}}
    assert result._object_name(reply(prefix+"sample_0.mp4"),operation,bucket,attempt).endswith("sample_0.mp4")
    for uri in ["https://example.com/file.mp4","gs://wrong-bucket/sample.mp4",prefix+"../sample.mp4",prefix+"%2e%2e/sample.mp4",prefix+"sample.mp4?token=x"]:
        with pytest.raises(pilot.VeoPilotDenied):
            result._object_name(reply(uri),operation,bucket,attempt)
    for count in [1,None,False]:
        with pytest.raises(pilot.VeoPilotDenied):
            result._object_name(reply(prefix+"sample_0.mp4",count),operation,bucket,attempt)
    with pytest.raises(pilot.VeoPilotDenied):
        result.retrieve_reviewed_clip(frame_moderator=lambda _:True,clip_moderator=lambda _:True)


def test_cloud_metadata_rejects_duplicate_generation(pilot):
    import cartoon_veo_result as result
    raw = (b'{"bucket":"test-bucket","name":"sample.mp4","contentType":"video/mp4",'
           b'"size":"12","generation":"123","generation":"456",'
           b'"md5Hash":"eHh4eHh4eHh4eHh4eHh4eA=="}')
    with pytest.raises(pilot.VeoPilotDenied, match="Unverified object metadata"):
        result._metadata(raw, "test-bucket", "sample.mp4")
