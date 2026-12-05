"""USGS continuous observations; collection is not flood assessment."""
import argparse
import json
import math
import os
import sqlite3
import time
from datetime import datetime, timezone
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from historical_freshness import timestamp

BASE = "https://api.waterdata.usgs.gov/ogcapi/v1/collections/"
PARAMETERS = {"00060": ("discharge","m3/s",0.028316846592),
              "00065": ("gauge_height","m",0.3048)}

def fetch(site, start=None, end=None, api_key=None):
    if bool(start) != bool(end):
        raise ValueError("Supply both historical bounds or neither")
    if start and timestamp(start) >= timestamp(end):
        raise ValueError("Invalid time interval")
    collection = "continuous" if start else "latest-continuous"
    for code in PARAMETERS:
        params = {"monitoring_location_id":site,"parameter_code":code,"limit":1000,"f":"json"}
        if start:
            params["datetime"] = start+"/"+end
        url = BASE+collection+"/items?"+urlencode(params)
        seen = set()
        while url:
            parsed = urlsplit(url)
            if parsed.scheme != "https" or parsed.netloc != "api.waterdata.usgs.gov" or url in seen:
                raise RuntimeError("Invalid pagination link")
            seen.add(url)
            headers = {"Accept":"application/geo+json"}
            if api_key:
                headers["X-Api-Key"] = api_key
            for attempt in range(4):
                try:
                    with urlopen(Request(url,headers=headers),timeout=60) as response:
                        payload = json.load(response)
                    break
                except (HTTPError,URLError) as exc:
                    if attempt == 3 or isinstance(exc,HTTPError) and exc.code not in (429,500,502,503,504):
                        raise
                    time.sleep(2**attempt)
            yield from payload["features"]
            link = next((x["href"] for x in payload.get("links",[]) if x.get("rel")=="next"),None)
            url = urljoin(url,link) if link else None

def normalize(feature, retrieved):
    p = feature["properties"]
    code = p["parameter_code"]
    variable, unit, factor = PARAMETERS[code]
    if p.get("value") is None:
        return None
    value = float(p["value"])
    if not math.isfinite(value) or value == -999999:
        return None
    observed = timestamp(p["time"])
    if observed > retrieved:
        raise ValueError("Future observation")
    return (p["monitoring_location_id"],str(p["time_series_id"]),variable,
            observed.isoformat(),value*factor,unit,retrieved.isoformat(),
            json.dumps(p,sort_keys=True))

def connect(path):
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS observations (
      source TEXT, series TEXT, variable TEXT, observed_at TEXT, value REAL,
      unit TEXT, first_seen TEXT, last_seen TEXT, provider_json TEXT,
      PRIMARY KEY(source,series,observed_at))""")
    return db

def store(db, rows):
    with db:
        db.executemany("""INSERT INTO observations VALUES (?,?,?,?,?,?,?,?,?)
          ON CONFLICT(source,series,observed_at) DO UPDATE SET
          value=excluded.value,last_seen=excluded.last_seen,provider_json=excluded.provider_json
          WHERE excluded.last_seen >= observations.last_seen""",
          [(*r[:7],r[6],r[7]) for r in rows])

def collect(db, site, start=None, end=None):
    count = 0
    batch = []
    for feature in fetch(site,start,end,os.getenv("USGS_API_KEY")):
        row = normalize(feature,datetime.now(timezone.utc))
        if row is not None:
            batch.append(row)
            count += 1
        if len(batch)>=1000:
            store(db,batch)
            batch.clear()
    store(db,batch)
    return count

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--site",required=True)
    p.add_argument("--db",default="usgs.sqlite")
    p.add_argument("--start")
    p.add_argument("--end")
    p.add_argument("--poll-seconds",type=int,default=0)
    a = p.parse_args()
    if a.poll_seconds < 0 or (a.poll_seconds and (a.start or a.end)):
        p.error("Polling requires latest mode and positive interval")
    if 0 < a.poll_seconds < 60:
        p.error("Poll interval must be at least 60 seconds")
    db = connect(a.db)
    try:
        while True:
            print(json.dumps({"retrieved_records":collect(db,a.site,a.start,a.end),
                              "cached_records":db.execute("SELECT count(*) FROM observations").fetchone()[0]}),flush=True)
            if not a.poll_seconds:
                break
            time.sleep(a.poll_seconds)
    finally:
        db.close()

if __name__ == "__main__":
    main()
