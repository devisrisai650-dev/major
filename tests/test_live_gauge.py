from datetime import datetime, timedelta, timezone
from services.live_gauge import interpret

NOW=datetime(2026,1,1,12,tzinfo=timezone.utc)

def payload(category="minor", age=15):
    return {"lid":"VICT2","usgsId":"08176500","inService":{"enabled":True},
            "status":{"observed":{"validTime":(NOW-timedelta(minutes=age)).isoformat(),
                                  "primary":24.1,"primaryUnit":"ft","floodCategory":category}}}

def test_current_provider_category():
    r=interpret(payload(),NOW)
    assert r["status"]=="CURRENT"
    assert r["label"]=="Minor flooding"

def test_stale_and_future_never_presented_as_current():
    assert interpret(payload(age=121),NOW)["status"]=="STALE_DATA"
    assert interpret(payload(age=-1),NOW)["status"]=="DATA_UNAVAILABLE"

def test_unknown_category_and_wrong_station():
    assert interpret(payload("not_current"),NOW)["status"]=="DATA_UNAVAILABLE"
    p=payload()
    p["usgsId"]="other"
    assert interpret(p,NOW)["status"]=="DATA_UNAVAILABLE"

def test_empty_and_out_of_service():
    assert interpret({},NOW)["status"]=="DATA_UNAVAILABLE"
    p=payload()
    p["inService"]["enabled"]=False
    assert interpret(p,NOW)["status"]=="DATA_UNAVAILABLE"
