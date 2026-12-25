# RIVA V3 radio-extension candidate — 2026-12-09

The user supplied the capacity audit summary (one seed, four 20-slot episodes per scenario, 160 arrivals each). Truth / delayed observed / robust relaxed delivery bounds: normal 160/160/122; severe 77/56/9; extreme 33/12/1; partition 0/0/0. Single-link opportunities without an existing direct action: severe 32 slots, extreme 27 slots. These are optimistic relaxed bounds, not achievable performance.

## Changes

- Explicit full-slot OMA endpoints (split 1 or 0) use only the allocated link. The legacy interior splits are unchanged. Opt-in V3 adds 48 actions to 216 direct actions, with WAIT/upload/forward remapped after the direct actions. Cost remains existing OMA cost with RIS switching; radio and energy are synthetic.
- Availability-conditioned, one-sided SNR residual calibration: for each channel, take the maximum positive prediction overestimate across jointly available RIS entries in each past slot. Use a rolling finite-rank quantile (alpha 0.1, window 256); insufficient samples yield infinity and exclude that channel. Samples accumulate across episodes per seed; no future measurements enter decisions. The original scalar conformal calibration is retained for historical compatibility and reported coverage. V3 reports separate finite conditional lower coverage and observed-available/actual-unavailable entry counts.
- Conditional coverage does NOT account for outage risk or imply joint 90% delivery reliability. The full post-slot CSI matrix is simulator feedback, not a demonstrated operational capability. Delay, outage process, actual rate evaluation, per-slot budget and RIVA V2 index remain unchanged. The availability gate uses the existing delayed observation; RIVA's existing online success feedback estimates attempted action reliability.
- Greedy V3 uses the same architecture and robust mask as RIVA V3. Separate single-link and calibration ablations isolate architectural effects; RIVA-specific ablations preserve the new architecture.

## Fast run (PowerShell)

    python -m pytest tests/test_riva_radio_environment.py tests/test_riva_slot_policy.py tests/test_channel_capacity_audit.py -q
    python -m experiments.benchmark_riva --input datasets/reference/observations.csv --scenarios normal severe extreme partition --seeds 1 --eval-episodes 4 --steps 20 --energy-budget 40 --policies riva_slot riva_slot_single riva_slot_link riva_slot_v3 greedy_v3 greedy --output riva_radio_smoke_v3.json

Compare useful delivery, reconstruction loss, energy, delay, and radio diagnostics. If smoke succeeds, run multiple seeds and budgets; compare the same horizon and budget. Use independent data after freezing settings. No neural training is needed for these policies. Legacy benchmark defaults remain unchanged.

The new tests are committed but have not been executed in the assistant environment. The new implementation is a candidate and no superiority, operational safety, novelty, or patentability is established.
