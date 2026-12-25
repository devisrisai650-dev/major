# RIVA startup validation decision

Source: user-provided riva_startup_validation.json, SHA256 a04ad27bc7bd9aa890a14322d2e0d43af5c06876bdc400525e5cfeec282c7197. Reported commit 86f064e426ee3237af600d86dffd8fa20c4a7f4e; dirty working tree. Reference CSV hash 2090c7986bc67936ce1686e16a80c6d32b3e6b943ccd4294f8682ce0883c5c8a. Full JSON parsed in assistant runtime. Exact expected identity multiset, slot/mode/wait counts, packet conservation, energy bounds, useful counts, reconstruction decomposition, relay/direct accounting, initial unbounded count and aggregate arrivals, useful ratio, energy and reconstruction loss checked: zero violations. Historical start timestamps matched across policies. 750 evaluation episodes, 15000 slots, 30000 arrivals, seeds 3–7, budget 20. No partition in this report; prior ablation tested partition. Not a simulator rerun.

|Scenario|Policy|Useful/2000|Reconstruction loss|Energy/useful|Missing/2000|
|---|---|---:|---:|---:|---:|
|normal|frozen|1463|.010334598|.663151|20|
|normal|cold RIVA|1530|.000808161|.633725|1|
|normal|cold Greedy|1527|.000809885|.634538|1|
|normal|cold AoI|1530|.000806437|.633725|1|
|normal|warm RIVA|1524|.000308161|.634738|0|
|severe|frozen|620|.062418506|1.477323|123|
|severe|cold RIVA|669|.003438621|1.408834|5|
|severe|cold Greedy|662|.010242989|1.424773|18|
|severe|cold AoI|674|.003413333|1.392122|5|
|severe|warm RIVA|681|.000972529|1.383598|0|
|extreme|frozen|195|.292747241|2.286462|583|
|extreme|cold RIVA|266|.031740345|2.271015|60|
|extreme|cold Greedy|268|.046026552|2.639254|88|
|extreme|cold AoI|265|.032198391|2.274566|61|
|extreme|warm RIVA|272|.001788621|2.224228|0|

Cold RIVA beats frozen useful counts in 5/5 normal, 4/5 severe, 5/5 extreme seeds. Extreme cold RIVA 266 vs 195 (+36.41% relative; +3.55 percentage points), missing 60 vs 583, total energy 604.09 vs 445.86. First episode across five extreme seeds: frozen 0 useful/200 targets and 200 missing; cold RIVA 25 useful, 21 missing; warm 27 useful, zero missing. Warm reference has zero missing across all three scenarios, but obtains independent development calibration using full simulated matrix feedback with collection cost excluded. No equal-cost field claim. Matched cold AoI has nearly identical reconstruction and slightly higher severe delivery; cold Greedy has slightly higher extreme useful count, more relay attempts and energy. No universal scheduler superiority. Primary original frozen algorithm remains unchanged. Zero-margin startup is a baseline fix, not established novelty.

Next: stop tuning on reference data. Prespecify independent hydrology replay from USGS 01638500 Potomac River at Point of Rocks, MD, 2026-01-01T00:00Z through 2026-01-15T00:00Z, subject to approved records, two expected series and chronological disjointness checked against actual reference CSV. Proposed window fixed before inspecting measurements; not asserted to be a flood event. Official station https://waterdata.usgs.gov/monitoring-location/USGS-01638500/ . Keep raw database, approved-only metadata, both input hashes, source and dirty status. Run existing benchmark_riva_startup.py with --test-input datasets/external_01638500/observations.csv --seed-start 8 --seeds 5 --episodes 10 --steps 20 --energy-budget 20 --output riva_startup_potomac.json. Default five policies; 750 evaluation episodes. If data incomplete/unapproved, document and choose a valid window without inspecting algorithm outcomes. No new algorithm or tuning until independent replay. Measured radio and costed partial CSI, systematic novelty verification and matched strong baselines still needed. Future candidate research question: receiver-information-aware allocation with limited, explicitly costed calibration feedback under startup/drift. Do not claim novelty or performance before comparison against pre-calibration and equivalent information budgets.
