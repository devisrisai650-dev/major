# RIVA external validation — 2026-12-11

## Protocol and integrity
Primary candidate was selected before this external result: riva_slot_v3_no_lookahead, with both V3 radio changes enabled and one-future-slot relay planning. Preserve full V3 and Greedy V3 as matched references. The user supplied riva_external_validation.json as Pasted text(10).txt. SHA-256 of uploaded bytes: 038207463079e2e838655da8e870288a713cf94bb0274094bef0b93f0303e0de. This identifies the uploaded result, not the original CSV.

The complete JSON was parsed: 450 unique expected evaluation episodes, 9000 slots, 5 seeds (indices 0–4, simulator seeds 10000–10004), 10 episodes per seed/policy/scenario, 20 slots per episode, 15 minutes per slot, 120-minute deadlines, budget 20 normalized energy units, lambda .025. No violations of packet conservation, slot or wait accounting, energy bounds, useful delivery count, reconstruction decomposition or relay attempt accounting. This is a result-file consistency check, not execution of the simulator or full regression suite.

The result config specifies datasets/reference/observations.csv for development and datasets/external_08168500/observations.csv for external evaluation. Planned station USGS 08168500, July 1–15 2025, approved-only historical replay and assumed 15-minute availability lag. The JSON does not embed input hashes or dates; actual CSV metadata and provenance still require preservation. Different station, same basin; event-focused historical replay, synthetic wireless channels. No neural training for these policies. Five simulation seeds are not five field sites.

## Aggregate results
All scenario-policy groups have 50 episodes, 1000 slots, 1994 arrivals, 2000 receiver reconstruction targets.

| Scenario | Policy | Useful packets | Useful % | Energy/useful | Mean delay min | Mean AoI min | Reconstruction loss |
|---|---|---:|---:|---:|---:|---:|---:|
|normal|Greedy V3|1454|72.9188|.664292|30.5786|41.8843|.02247663|
|normal|Full V3|1455|72.9689|.664729|30.45|41.7557|.02222124|
|normal|Simplified V3|1455|72.9689|.664729|30.45|41.7557|.02222124|
|severe|Greedy V3|663|33.2497|1.413756|45.4679|82.6617|.10232624|
|severe|Full V3|664|33.2999|1.416988|34.3563|68.2811|.07859745|
|severe|Simplified V3|667|33.4504|1.410615|34.3563|67.8761|.07855546|
|extreme|Greedy V3|197|9.8796|3.033452|60.2936|142.0069|.30692006|
|extreme|Full V3|195|9.7793|2.685846|36.7442|124.7447|.27957732|
|extreme|Simplified V3|193|9.6790|2.438549|35.1190|120.3599|.29506366|

Simplified versus matched Greedy: severe 4 more useful packets, 23.23% lower pooled reconstruction loss, 24.44% lower mean episode delay, 17.89% lower mean AoI. Extreme 4 fewer useful packets, 19.61% lower energy/useful, 41.75% lower mean delay, 15.24% lower mean AoI; pooled reconstruction loss 3.86% lower but not robust across five seeds. Full V3 has better extreme reconstruction and two more useful packets than simplified, at greater energy cost; the primary candidate stays fixed to avoid selection on external outcomes.

## Paired seed analysis for the primary candidate
Recomputed from all episode records: for each seed aggregate useful/arrivals, reconstruction loss/targets, energy/useful, and mean of defined episode delay and AoI. Take simplified minus Greedy, then average over five paired seeds. Enumerate all 5^5 ordered seed-resampling draws for percentile 95% intervals (descriptive, not definitive significance tests; five seeds on one replay dataset).

| Scenario | Metric | Mean difference | 95% percentile interval |
|---|---|---:|---|
|normal|useful ratio|.0005|[-.0015,.003]|
|severe|useful ratio|.002013|[-.003497,.007523]|
|extreme|useful ratio|-.002010|[-.004030,0]|
|severe|reconstruction loss|-.023771|[-.038885,-.007745]|
|extreme|reconstruction loss|-.011856|[-.039021,.021583]|
|severe|delay min|-11.1116|[-12.6156,-9.7838]|
|severe|AoI min|-14.7856|[-19.8769,-9.2006]|
|extreme|delay min|-25.2913|[-30.5806,-18.1464]|
|extreme|AoI min|-22.0032|[-32.0112,-13.7400]|
|extreme|energy/useful|-.601297|[-.721077,-.481518]|

Simplified delay and AoI are lower in all five paired seeds in severe and extreme; extreme energy/useful lower in all five; severe reconstruction loss lower in four of five. No convincing general delivery-rate improvement over matched Greedy. Delay and AoI condition on defined episode outcomes, report missingness and useful delivery too. The benchmark's stored paired_riva_v3_differences compares full V3, not the preselected simplified policy.

## Limitations and architecture utilization
All policies have zero receiver_interval_evaluated in external replay. ReceiverUncertainty.fit keys calibration by source, variable, unit and age; estimate returns an infinite radius for unseen series, and utility suppresses the unavailable interval bonus. This is distinct from radio SNR calibration, which operated with conditional lower coverage normal 90.02%, severe 89.20%, extreme 89.38% (conditional on both observed and actual availability). No external receiver interval coverage or field radio reliability claim.
Simplified direct slots by mode: normal OMA 700, NOMA 21, RSMA 0; severe OMA 612, NOMA 36, RSMA 15; extreme OMA 333, NOMA 18, RSMA 3. OMA dominates, do not claim superiority of NOMA/RSMA without matched access-mode ablation. Extreme simplified relay attempts 15 with one relay delivery versus Greedy 118 attempts/three deliveries and full 57 attempts/three deliveries. The evidence supports avoiding unproductive attempts, not high relay reliability. Extreme delivery remains below 10%.

## Freeze gate
Keep candidate unchanged. Preserve uploaded JSON, station CSV and metadata, exact source commit and dependency versions. Run full pytest suite and resolve genuine failures without tuning on external outcomes. Verify provenance before definitive release. Comprehensive literature and patent prior-art review, mode-specific ablations, broader geographical and measured-radio validation remain open. Core may be frozen as a research simulator after regression; not a field-ready emergency system. Frontend integration must label replay/simulated data separately from live official observations. No source code modified in this documentation step.
