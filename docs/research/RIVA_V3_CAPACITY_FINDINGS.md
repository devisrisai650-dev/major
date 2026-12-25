# V3 capacity analysis and next controlled experiment

2026-12-11. User-supplied riva_v3_capacity_audit.json, SHA256 cafbeec9e4c78f20b221245f23ba3ae6dbb6bf6714594498690497f4031716e7. Source commit 5414bbb583ae418953f07c72fde9e30c16dc190d. Reference CSV hash 2090c7986bc67936ce1686e16a80c6d32b3e6b943ccd4294f8682ce0883c5c8a. Dirty worktree recorded. Parsed all 120 episode records, 2400 slots, 4800 arrivals. Checked expected episode identity, mode/wait counts, packet conservation, budget, nested bounds, reconstruction decomposition, relay accounting, partition behavior and summary sums: no violations found. This is result-file consistency, not independently rerunning the simulator or DP from raw traces.

Each scenario has 1200 arrivals. All delivered packets in this report are useful.

|Scenario|Truth unlimited|Truth budgeted|Observed|Calibrated|Actual|
|---|---:|---:|---:|---:|---:|
|normal|1200|960|960|936|869|
|severe|856|788|678|622|416|
|extreme|353|353|211|140|112|
|partition|0|0|0|0|0|

Extreme: 847 arrivals beyond unlimited relaxed true-channel bound; energy gap zero; 142 observation gap; 71 calibration gap; 28 residual relaxed gap. These differences are not causal failure attribution. Offline DP has privileged trace and relaxed arrivals, packet identities, deadlines and switching cost. 213 is the difference between true and calibrated bounds, not attainable recovery. Actual/calibrated 92.84%, 66.88%, 80.00% respectively. Normal/severe/extreme total energy 580.05/565.6/279.05; relay deliveries 12/7/0. More energy alone cannot increase the recorded extreme relaxed bound. Complete partition zero.

## Controlled next experiment
Compare frozen_riva, raw_mask_riva (no direct SNR margin), coldstart_riva (zero margin ONLY when per-channel radius is infinite). Same observed availability, direct action space, relay masks, cost, utility, ranking, slot-index formula, simulator, seed and episode parameters. Raw and cold-start policies are not calibrated reliability guarantees; attempted losses and energy may increase. Do not treat removing calibration as a novel contribution. Use direct packets per attempt (not success probability), useful delivery, pooled reconstruction loss, energy per useful delivery, delay/AoI with undefined counts, and paired seed differences. This is development-only diagnosis; no external retuning. Follow-up candidate for delayed availability needs causal belief or probing cost, independent evaluation and prior-art check, not just relaxed masks.

Run:
    python -m pytest tests/test_riva_mask_ablation.py -q
    python -m experiments.benchmark_riva_mask_ablation --input datasets/reference/observations.csv --seeds 3 --episodes 10 --steps 20 --energy-budget 20 --output riva_mask_ablation.json

360 episodes, 7200 slots. Frozen source unchanged; added isolated experiment on riva-research-next. New tests not executed by assistant. No guaranteed improvement. Preserve uncommitted local changes.
