# RIVA V3 energy sensitivity and candidate freeze

Two complete user-provided JSON files riva_energy_10.json and riva_energy_20.json were parsed. Each has 360 distinct expected episode identities, three seeds, ten 20-slot episodes per seed/policy/scenario, four policies and three scenarios. Across 720 records (14,400 slots), zero packet conservation, mode-slot accounting, wait accounting, energy-bound, useful delivery count or reconstruction decomposition violations. These checks do not certify simulator correctness or replace pytest.

| Budget | Scenario | Full V3 useful % | V3 no-lookahead useful % | Greedy V3 useful % | Full energy/useful | No-lookahead energy/useful | Greedy energy/useful |
|---|---|---:|---:|---:|---:|---:|---:|
|10|normal|34.8333|34.8333|34.8333|.680646|.680646|.680072|
|10|severe|17.75|17.8333|17.75|1.299906|1.2938|1.294789|
|10|extreme|7.75|7.8333|7.25|2.546022|2.330638|2.874138|
|20|normal|72.4167|72.4167|72.3333|.667491|.667491|.666924|
|20|severe|34.0833|34.6667|34.25|1.392298|1.3596|1.375961|
|20|extreme|9.3333|9.3333|9.3333|2.705357|2.491518|3.079107|

At budget 10 the simplified variant delivers 94 extreme packets vs Greedy 87 and full V3 93, no successful relay deliveries for any of those policies. Mean episode delay 35.5 vs Greedy 51.87 min, energy per useful delivery 18.91% lower. At budget 20 severe simplified delivery 416 vs Greedy 411 and full 409; mean AoI 66.72 vs Greedy 83.50 min, but reconstruction loss .051312 vs Greedy .045037 (worse). Extreme budget 20 112 delivered for all three, lower energy of simplified variant. At budget 10 normal 418 delivered for all three; high AoI despite small normalized reconstruction error. No universal superiority. Existing aggregate episode delay/AoI excludes undefined episodes. Three paired seeds are exploratory, not definitive inference.

## Candidate selection before external outcomes
Freeze existing riva_slot_v3_no_lookahead (one-future-slot approximation, not zero anticipation) as primary candidate; retain full multi-slot RIVA V3 and matched Greedy V3 as references. No source code/weights changed. The no-error ablation changes utility weights as well as reconstruction term, so its interpretation is limited. Multi-slot continuation DP remains a theoretical component and comparison, not empirically validated as improving performance. Primary candidate selected on development outcomes, not external outcomes.

External evaluation choice: USGS 08168500 (Guadalupe River above Comal River at New Braunfels), July 1–15 2025 UTC, event-focused stress test, not representative random sample. USGS station page https://waterdata.usgs.gov/monitoring-location/USGS-08168500 lists continuous discharge and gauge height. Exact historical completeness, approval and API response compatibility not yet checked. Different station but same river basin; external hydrological replay only, not independent physical radio measurements. Transfer normalization from original reference only; no tuning on external results. Five seeds include three previously used seed indices, so two additional seed indices, not five new ones. Test budget 20 first with existing full, simplified and matched Greedy; retain results even if negative. Existing CSV is now development data, not a virgin test. Additional geographic diversity, true measured radio and broader evaluation remain open.
