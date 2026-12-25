"""Download historical USGS instantaneous values for offline simulation."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from floodai.historical_freshness import timestamp

PARAMETERS = {"00060": ("discharge", "m3/s", 0.028316846592),
              "00065": ("gauge_height", "m", 0.3048)}


def normalize(payload, delay_minutes):
    if delay_minutes < 0:
        raise ValueError("Availability delay cannot be negative")
    rows = {}
    for series in payload["value"]["timeSeries"]:
        code = series["variable"]["variableCode"][0]["value"]
        if code not in PARAMETERS:
            continue
        variable, unit, factor = PARAMETERS[code]
        source = "USGS:" + series["sourceInfo"]["siteCode"][0]["value"]
        missing = series["variable"].get("noDataValue", -999999)
        for group in series["values"]:
            for entry in group["value"]:
                value = float(entry["value"])
                if value == float(missing) or value == -999999:
                    continue
                import math
                if not math.isfinite(value):
                    continue
                observed = timestamp(entry["dateTime"])
                available = observed + timedelta(minutes=delay_minutes)
                row = dict(source=source,variable=variable,
                           observed_at=observed.isoformat(),available_at=available.isoformat(),
                           value=value*factor,unit=unit,
                           qualifiers=";".join(entry.get("qualifiers",[])))
                key = (source,variable,observed)
                if key in rows and rows[key] != row:
                    raise ValueError("Conflicting duplicate observations")
                rows[key] = row
    return sorted(rows.values(),key=lambda r:(r["available_at"],r["source"],r["variable"]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--site",required=True)
    p.add_argument("--start",required=True)
    p.add_argument("--end",required=True)
    p.add_argument("--delay-minutes",type=float,required=True)
    p.add_argument("--output",required=True)
    args = p.parse_args()
    if not 0 <= args.delay_minutes < float("inf"):
        p.error("Delay must be finite and nonnegative")
    if datetime.fromisoformat(args.start) >= datetime.fromisoformat(args.end):
        p.error("Start must precede end")
    url = "https://waterservices.usgs.gov/nwis/iv/?" + urlencode({
        "format":"json","sites":args.site,"startDT":args.start,
        "endDT":args.end,"parameterCd":"00060,00065","siteStatus":"all"})
    with urlopen(url,timeout=120) as response:
        raw = response.read()
    rows = normalize(json.loads(raw),args.delay_minutes)
    if not rows:
        raise RuntimeError("No usable observations returned; check site and dates")
    out = Path(args.output)
    out.mkdir(parents=True,exist_ok=False)
    (out/"raw.json").write_bytes(raw)
    with (out/"observations.csv").open("w",newline="",encoding="utf-8") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    metadata = dict(provider="USGS",url=url,retrieved_at=datetime.now(timezone.utc).isoformat(),
                    sha256=hashlib.sha256(raw).hexdigest(),records=len(rows),
                    availability_delay_minutes=args.delay_minutes,
                    availability_is_assumed=True,simulation_only=True,
                    quality_note="Provider qualifiers retained; not independently quality screened.")
    (out/"metadata.json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
    print(json.dumps(metadata,indent=2))


if __name__ == "__main__":
    main()
