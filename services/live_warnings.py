"""Live official NWS flood notices for the Victoria gauge point.

No inference from weather, gauge height or simulated channel data.
Email forwarding is disabled by default and limited to one explicitly configured address.
"""
import asyncio
from datetime import datetime, timezone
import hashlib
import logging
import os

import requests
from fastapi import APIRouter, Depends
from services.auth_service import (require_user, validate_email, reserve_alert_dispatch,
    finish_alert_dispatch, release_alert_dispatch)
from services.email_service import send_email

router = APIRouter()
logger = logging.getLogger(__name__)
URL = "https://api.weather.gov/alerts/active"
POINT = "28.7928,-97.0128"
REGION = "NWS-VICT2"
EVENTS = {"Flood Warning", "Flash Flood Warning", "Flood Watch", "Flash Flood Watch",
          "Flood Advisory", "Coastal Flood Warning", "Coastal Flood Watch",
          "Coastal Flood Advisory", "Lakeshore Flood Warning", "Lakeshore Flood Watch",
          "Lakeshore Flood Advisory"}

def parse_time(value):
    t = datetime.fromisoformat(value.replace("Z","+00:00"))
    if t.tzinfo is None or t.utcoffset() is None:
        raise ValueError("Missing timezone")
    return t

def interpret_alerts(payload, now):
    if not isinstance(payload,dict) or not isinstance(payload.get("features"),list):
        raise ValueError("Invalid NWS feature collection")
    if (payload.get("pagination") or {}).get("next"):
        raise ValueError("Incomplete alert collection")
    alerts = {}
    for feature in payload["features"]:
        p = feature["properties"]
        event = p.get("event")
        if event not in EVENTS:
            continue
        if p.get("status") != "Actual" or p.get("messageType") not in ("Alert","Update"):
            continue
        sent = parse_time(p["sent"])
        effective = parse_time(p["effective"])
        end = parse_time(p.get("ends") or p["expires"])
        if sent > now or effective > now or end <= now:
            continue
        identity = p.get("id") or feature.get("id")
        if not isinstance(identity,str) or not identity.strip():
            raise ValueError("Missing official alert ID")
        alerts[identity] = {"id":identity,"event":event,"sent":sent.isoformat(),
            "effective":effective.isoformat(),"ends":end.isoformat(),
            "headline":str(p.get("headline") or event),
            "area":str(p.get("areaDesc") or ""),
            "instruction":str(p.get("instruction") or ""),
            "description":str(p.get("description") or ""),
            "sender":str(p.get("senderName") or "National Weather Service")}
    ordered=sorted(alerts.values(),key=lambda x:(not x["event"].endswith("Warning"),x["id"]))
    return {"status":"ACTIVE" if ordered else "NONE_REPORTED",
            "checked_at":now.isoformat(),"source":"National Weather Service",
            "location":"Victoria gauge point, Texas, USA","alerts":ordered,
            "notice":"No active alert reported is not an all-clear. Follow official local guidance."}

def fetch_alerts():
    try:
        response=requests.get(URL,params={"point":POINT},
            headers={"Accept":"application/geo+json",
                     "User-Agent":os.getenv("FLOODAI_NWS_USER_AGENT","FLOOD-RISE research prototype")},
            timeout=15,allow_redirects=False)
        if response.status_code!=200:
            raise ValueError("Unexpected NWS HTTP status")
        return interpret_alerts(response.json(),datetime.now(timezone.utc))
    except (requests.RequestException,ValueError,TypeError,KeyError,AttributeError):
        return {"status":"UNAVAILABLE","checked_at":datetime.now(timezone.utc).isoformat(),
                "source":"National Weather Service","location":"Victoria gauge point, Texas, USA",
                "alerts":[],"notice":"Warning feed unavailable; check official sources directly."}

@router.get("/api/live/warnings")
def live_warnings(user:dict=Depends(require_user)):
    return fetch_alerts()

def forward_alerts(result, recipient):
    """Forward current actual warning products, never tests or watch/advisory products."""
    if result.get("status")!="ACTIVE":
        return 0
    recipient=validate_email(recipient)
    sent=0
    for item in result["alerts"]:
        if not item["event"].endswith("Warning"):
            continue
        if parse_time(item["ends"])<=datetime.now(timezone.utc):
            continue
        # Dedup per official product ID AND recipient; updates with new IDs can be sent.
        event_id=hashlib.sha256((recipient+"\n"+item["id"]).encode()).hexdigest()
        if not reserve_alert_dispatch(REGION,"NWS_FORWARD",event_id):
            continue
        try:
            send_email(recipient,"FLOOD-RISE | NWS "+item["event"]+" | Victoria, TX",
                "Forwarded official NWS notice for the Victoria gauge point.\n\n"+
                item["headline"]+"\nArea: "+item["area"]+"\nIssued: "+item["sent"]+
                "\nEnds: "+item["ends"]+"\nIssuer: "+item["sender"]+
                "\n\n"+item["description"]+"\n\n"+item["instruction"]+
                "\n\nOfficial source: https://www.weather.gov/\n"+
                "Do not rely on this email as your only emergency warning channel.")
        except Exception:
            release_alert_dispatch(REGION,"NWS_FORWARD",event_id)
            logger.exception("NWS forwarding failed")
            continue
        finish_alert_dispatch(REGION,"NWS_FORWARD",event_id,1)
        sent+=1
    return sent

async def monitor():
    while True:
        try:
            recipient=os.getenv("FLOODAI_NWS_ALERT_RECIPIENT","").strip()
            if recipient:
                await asyncio.to_thread(lambda: forward_alerts(fetch_alerts(),recipient))
        except Exception:
            logger.exception("NWS warning monitor failed")
        await asyncio.sleep(300)

def start_warning_monitor():
    if os.getenv("FLOODAI_NWS_ALERT_ENABLED","false").lower()!="true":
        return None
    if not os.getenv("FLOODAI_NWS_ALERT_RECIPIENT","").strip():
        logger.warning("NWS alert forwarding disabled: no explicit recipient")
        return None
    return asyncio.create_task(monitor(),name="flood-rise-nws-monitor")

async def stop_warning_monitor(task):
    if task is not None:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
