from datetime import datetime, timedelta, timezone
import pytest
from services import live_warnings as w

NOW=datetime(2026,1,1,12,tzinfo=timezone.utc)

def feature(event="Flood Warning",status="Actual",kind="Alert",end=60):
    return {"properties":{"id":"urn:oid:test-fixture","event":event,"status":status,
        "messageType":kind,"sent":(NOW-timedelta(minutes=10)).isoformat(),
        "effective":NOW.isoformat(),"ends":(NOW+timedelta(minutes=end)).isoformat(),
        "headline":"Synthetic test fixture","description":"Fixture only","instruction":""}}

def test_actual_active_warning():
    r=w.interpret_alerts({"features":[feature()]},NOW)
    assert r["status"]=="ACTIVE"
    assert r["alerts"][0]["event"]=="Flood Warning"

@pytest.mark.parametrize("f",[feature(status="Test"),feature(kind="Cancel"),
    feature(end=0),feature(event="Wind Advisory")])
def test_irrelevant_products_excluded(f):
    assert w.interpret_alerts({"features":[f]},NOW)["status"]=="NONE_REPORTED"

def test_malformed_and_incomplete_feed():
    for payload in ({},{"features":[],"pagination":{"next":"more"}}):
        with pytest.raises(ValueError):
            w.interpret_alerts(payload,NOW)

def test_email_dedup_and_watch_exclusion(monkeypatch):
    calls=[]; reserved=set()
    def reserve(region,status,event):
        if event in reserved:return False
        reserved.add(event);return True
    monkeypatch.setattr(w,"reserve_alert_dispatch",reserve)
    monkeypatch.setattr(w,"finish_alert_dispatch",lambda *args:None)
    monkeypatch.setattr(w,"send_email",lambda *args:calls.append(args))
    future=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()
    item=w.interpret_alerts({"features":[feature()]},NOW)["alerts"][0]
    item["ends"]=future
    result={"status":"ACTIVE","alerts":[item,dict(item,id="watch",event="Flood Watch")]}
    assert w.forward_alerts(result,"test@example.invalid")==1
    assert w.forward_alerts(result,"test@example.invalid")==0
    assert len(calls)==1
    assert calls[0][0]=="test@example.invalid"

def test_no_mail_on_unavailable_feed(monkeypatch):
    monkeypatch.setattr(w,"send_email",lambda *args:pytest.fail("Unexpected email"))
    assert w.forward_alerts({"status":"UNAVAILABLE"},"test@example.invalid")==0
