"""Live-only gauge status. Never infer a flood warning or all-clear."""
from datetime import datetime, timezone
import math
import requests
from fastapi import APIRouter, Depends
from services.auth_service import require_user

router = APIRouter()
URL = "https://api.water.noaa.gov/nwps/v1/gauges/VICT2"
SOURCE = "https://water.noaa.gov/gauges/vict2"
CATEGORIES = {"no_flooding":"Below flood stage", "normal":"Below flood stage",
              "action":"Action stage", "minor":"Minor flooding",
              "moderate":"Moderate flooding", "major":"Major flooding"}

def interpret(payload, now):
    result = {"station":"Guadalupe River at Victoria, Texas, USA",
              "usgs_id":"08176500","source_url":SOURCE,"source":"NOAA/NWS NWPS",
              "checked_at":now.isoformat(),"status":"DATA_UNAVAILABLE",
              "label":"Live gauge data unavailable","observed_at":None,
              "age_minutes":None,"primary":None,"primary_unit":None,
              "secondary":None,"secondary_unit":None,"category":None,
              "reason":"No current authoritative category.",
              "notice":"Gauge category is not an official warning or all-clear."}
    if str(payload.get("lid","")).upper()!="VICT2" or str(payload.get("usgsId",""))!="08176500":
        result["reason"]="Station identity could not be verified."
        return result
    if payload.get("inService",{}).get("enabled") is False:
        result["reason"]="Gauge reported out of service."
        return result
    obs=payload.get("status",{}).get("observed") or {}
    try:
        observed=datetime.fromisoformat(obs["validTime"].replace("Z","+00:00"))
        if observed.tzinfo is None: raise ValueError("Timezone missing")
        age=(now-observed).total_seconds()/60
    except (ValueError,TypeError,KeyError,AttributeError):
        result["reason"]="Observation timestamp unavailable."
        return result
    result.update(observed_at=observed.isoformat(),age_minutes=age)
    if not 0<=age<=120:
        result.update(status="STALE_DATA" if age>120 else "DATA_UNAVAILABLE",
                      label="Gauge data delayed" if age>120 else "Invalid observation time",
                      reason="Observation is outside the configured two-hour freshness window.")
        return result
    for k in ("primary","secondary"):
        v=obs.get(k)
        unit=obs.get(k+"Unit")
        if isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v!=-9999 and isinstance(unit,str) and unit.strip():
            result[k]=v
            result[k+"_unit"]=unit
    cat=str(obs.get("floodCategory","")).strip().lower().replace(" ","_").replace("-","_")
    if cat in CATEGORIES and result["primary"] is not None:
        result.update(status="CURRENT",label=CATEGORIES[cat],category=cat,
                      reason="Observed category reported by NOAA/NWS for this gauge.")
    return result

@router.get("/api/live/gauge")
def live_gauge(user:dict=Depends(require_user)):
    try:
        response=requests.get(URL,timeout=12)
        response.raise_for_status()
        data=response.json()
        return interpret(data,datetime.now(timezone.utc))
    except (requests.RequestException,ValueError,TypeError,AttributeError):
        return interpret({},datetime.now(timezone.utc)) | {"reason":"Live NOAA request failed or response was invalid."}
