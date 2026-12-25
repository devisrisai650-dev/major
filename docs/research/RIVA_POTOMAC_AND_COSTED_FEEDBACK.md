# Independent Potomac replay and next costed-feedback experiment

## Verified result file

User-supplied riva_startup_potomac.json SHA256 992c7fbd65a91305f2b3d8593c2e0ec0e5694cd2b2811637eb320bd4cf37aa08. Parsed complete JSON locally: 750 expected distinct episode identities, 15000 slots, 29565 arrivals, 29790 reconstruction targets across all groups. Verified packet conservation, slot/mode and wait counts, energy bounds, useful counts, reconstruction decomposition and bounds, relay/direct accounting, paired start timestamps and arrival counts, and stored aggregate arrivals/useful ratio/reconstruction/energy/missingness. No observed violations in these checks. Not a rerun. Source commit 86f064e426ee3237af600d86dffd8fa20c4a7f4e; dirty worktree recorded. External CSV hash in report 9ea3f3350163ced9419f1d0d5f9a221b01d3039732c89e6baae36449b1f850fb matches user-pasted replay metadata. Metadata reports Jan 1–15 2026, 2641 accepted/retained, no rejected or artificially missing records, include_unapproved false, assumed 15-minute availability delay. Raw CSV/database not provided, so no independent verification of station IDs, series, timestamps, quality flags, or CSV bytes. No claim all timestamps present. Evaluation starts Jan 1 13:45 UTC to Jan 14 17:45 UTC. Simulated radio only.

Each group 1971 arrivals, 1986 reconstruction targets, 50 episodes. Seeds 8–12.

| Scenario | Policy | Useful | Loss | Energy/useful | Missing |
|---|---|---:|---:|---:|---:|
|normal|frozen|1427|.013989036|.680434|21|
|normal|cold RIVA|1492|.003066303|.650087|0|
|normal|cold Greedy|1500|.003408840|.644667|0|
|normal|cold AoI|1492|.003066303|.650087|0|
|normal|warm RIVA|1501|.002863030|.645849|0|
|severe|frozen|624|.060226845|1.494535|102|
|severe|cold RIVA|680|.009580726|1.400206|2|
|severe|cold Greedy|670|.015000069|1.420672|2|
|severe|cold AoI|688|.009840397|1.375785|2|
|severe|warm RIVA|690|.008701124|1.383638|0|
|extreme|frozen|215|.253017797|2.299395|476|
|extreme|cold RIVA|292|.028463923|2.229110|21|
|extreme|cold Greedy|293|.035631853|2.495358|27|
|extreme|cold AoI|292|.026552491|2.220514|21|
|extreme|warm RIVA|292|.020202415|2.235753|6|

Cold RIVA useful counts exceed frozen in all five seeds per scenario. Extreme relative delivery +35.81%, reconstruction loss -88.75%, energy/useful -3.06%, total energy +31.66%. Relative to matched cold Greedy severe/extreme loss reduction 36.13%/20.12%; delay reduction 25.37%/44.48%. Cold AoI equals RIVA normal and extreme useful counts, exceeds RIVA severe count in every paired seed. Extreme AoI lower loss and energy/useful. Warm reference has separate full-matrix simulated calibration with collection cost excluded; not equal-cost. All external receiver interval evaluations zero (unseen station), distinguish from radio residual calibration. Preserve negative results; no universal superiority, no proof of novelty. Potomac is now inspected; do not reuse as untouched final test.

## Next: selected-link additional feedback under energy cost

Prior art overlaps generic channel probing and feedback optimization: https://dspace.mit.edu/entities/publication/555ef029-d588-4cf6-bb64-c860958608d4 ; https://doi.org/10.1109/TMC.2009.140 ; https://ieeexplore.ieee.org/abstract/document/11052735 . Abstract/bibliographic screening only, no new novelty or patentability assertion.

New riva_costed_feedback.py, benchmark_riva_costed_feedback.py and tests/test_riva_costed_feedback.py on experimental branch only. All policies receive same inherited delayed noisy full CSI matrix and ACKs, free as before. Restrict *additional contemporaneous SNR calibration* to requested selected link/RIS entries, available after transmission slot. Request cost 0.10 normalized energy per entry (even failed report); no separate airtime or measured joules. All selected-entry samples pooled by channel; not a simultaneous max residual over all RIS, no coverage guarantee. Zero provisional margin until enough samples, finite empirical margin thereafter. Legacy scalar full-matrix calibration disabled; selected calibration mask excludes unrequested residuals. Four policies same RIVA utility/ranking, radio and relay model: no_report (raw), all_selected, startup_only (collect on unbounded channels), value_gate. Candidate per-entry proxy G=sum positive receiver utility times eligible-stream fractional rate sensitivity to a 3 dB downward perturbation, divided by 1+channel sample count. Request when G > 0.025*report_cost. This is a heuristic, not expected VoI or proven optimum. Cost included in feasibility and score; no current true CSI used in request plan. No new real hardware or extra data delivery capability. Selected samples can be biased, reporting assumed possible when observed and actual available. All constants exploratory, not field-calibrated.

Run development smoke (new seed 13, 4 episodes, four scenarios, four policies = 64 evaluation episodes, 1280 slots). Test code not executed by assistant.
    python -m pytest tests/test_riva_costed_feedback.py -q
    python -m experiments.benchmark_riva_costed_feedback --input datasets/reference/observations.csv --seed-start 13 --seeds 1 --episodes 4 --steps 20 --energy-budget 20 --report-cost 0.10 --output riva_costed_feedback_smoke.json

Check report energy included, no unrequested samples, partition zero, loss and delivery/energy tradeoff. Continue only if justified; compare at multiple costs and against matched simple baselines, then new untouched data and seeds. No guaranteed improvement. Need physical CSI/airtime model and measured data, clean reproducibility and literature/patent verification before strong journal claims.
