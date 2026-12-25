# FLOOD-RISE research showcase

Keep the existing v1 and queued results. Do not overwrite old experiment files.
This branch does not include the separate SHIELD invention.

## Windows PowerShell quick start

```powershell
git pull origin flood-rise-v2
python -m pip install -r requirements-showcase.txt
python -m pytest -q
python -m streamlit run flood_rise_dashboard.py
```

The dashboard loads the existing datasets/reference/observations.csv and forecast
JSON results, if present. Upload RL summary.json and training/evaluation CSV
on the RL page. The peer laboratory runs a fresh paired synthetic experiment
when its controls change. Streamlit is local; no public deployment required.

## Historical traffic / RL smoke run

```powershell
python -m experiments.train_flood_rise --historical-csv datasets/reference/observations.csv --episodes 4 --eval-episodes 4 --steps 20 --output outputs/historical_smoke
```

Then a development experiment:

```powershell
python -m experiments.train_flood_rise --historical-csv datasets/reference/observations.csv --episodes 200 --eval-episodes 40 --steps 40 --output outputs/historical_v1
python -m floodai.peer_reliability --trials 200 --seeds 10 --output peer_results.json
```

Use new output names on repeat runs. Historical slots default to 15 minutes;
this is a hydrology/traffic abstraction and not actual radio latency.
The last 20% of unique availability timestamps are held out for RL evaluation.
Normalization is fit to earlier observations only. Each episode starts with
an empty receiver state, selects a historical window, and uses a simulated
wireless channel. Gauge observations receive uniform HIGH scheduling priority,
not a verified emergency classification. The receiver score uses measured
freshness gain and innovation relative to the latest delivered value; no
forecast uncertainty is currently used in this queue.

## Interpretation

* Historical measurements are not current flood conditions. Flood risk is NOT_ASSESSED.
* Peer communication uses synthetic per-hop conditional success, common/local
  correlated outages, abstract energy costs, explicit forward and reverse hops,
  and bounded retries. It is not actual networking, a physical RIS propagation
  model, persistent storage across episodes, or the distributional RL agent.
* No delivery possible during complete partition. No 99% reliability guarantee.
* Historical RL and peer communication lab remain separate experiments.
* Earlier queued per-slot delivery results must be rerun after accounting fix.
* Final journal claims need independent station/event validation, paired
  baselines, ablations, calibrated channel/energy evidence and statistical analysis.
* Do not publish separate confidential SHIELD code or unverified patent claims.
