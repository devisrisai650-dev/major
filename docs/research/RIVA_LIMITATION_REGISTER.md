# FLOOD-RISE limitation register — 2026-12-11

Frontend deferred. Freeze the reported tested research core at 855467198e298d8cb12759bc00de3f73db511b5a. The user reported 255 passing tests; this is not field validation. No executable policy changes in this register.

P0 = address before strong journal claims; P1 = improve scientific scope; P2 = application or field deployment extension. An item is closed only with evidence, not by describing a proposed solution. A negative result is a valid outcome. Preserve existing primary candidate riva_slot_v3_no_lookahead and all negative results; exploratory modifications require a separate experimental branch and a fresh holdout.

| ID | Priority | Limitation | Resolution and acceptance evidence |
|---|---|---|---|
| L01 | P0 | Extreme delivery 193/1994 (9.679%) versus matched Greedy 197/1994 | V3 capacity audit including energy, deadlines and single-link actions; separate physical feasibility from scheduler regret. If capacity is exhausted, state limitation rather than invent gains. |
| L02 | P0 | Attribution of gains to ranking vs allocation is confounded | Matched 2x2 factorial crossing receiver ranking and action scoring; keep radio, traffic, masks, costs and paired seeds fixed. Report effects and interaction. |
| L03 | P0 | OMA dominates; no isolated evidence that NOMA/RSMA helps | Compare adaptive mode set with OMA-only (including fallback), OMA+NOMA, OMA+RSMA; pure mode-only comparisons explicitly remove fallback and are secondary. Report equal-resource and action-set differences. |
| L04 | P0 | Small sample of seeds, repeated overlapping episodes | Pre-specify >=20 paired simulator seeds where feasible; distinguish independent replay windows/sites from repeated seeds; report site/window and seed uncertainty, missing values, effect sizes. |
| L05 | P0 | Only same-basin hydrological external test; selected event may not generalize | Reserve different basin and later date, verify station IDs, units, series, approvals, gaps and no overlap; freeze development scales. No retuning on held-out outcomes. |
| L06 | P0 | Original benchmark JSON lacks input hashes | Preserve CSVs, replay metadata, raw provider data, output hashes, commit and dirty status, dependency versions; rerun a documented subset. New hashes do not prove original input provenance. |
| L07 | P0 | Unverified first-in-literature and patent claims | Verify bibliography against original records, full-text comparison, systematic search log, patent family/priority/claim chart; qualified patent review for legal conclusions. |
| L08 | P0 | Conditional latency/AoI can hide total failures | Report undefined episode counts, missing fraction, deadline success, tail delay and age distribution; add explicitly capped/penalized all-slot AoI as secondary metric with declared convention. |
| L09 | P0 | Ideal synthetic channel and full matrix feedback | Limit current claims to simulation; compare partial feedback, observation latency, overhead and model mismatch; measured radio evidence needed for field claims. |
| L10 | P0 | Normalized energy is not joules | Maintain normalized comparisons; separately specify calibrated RF/processing/idle/CSI/RIS/relay costs and units. Require measurement or justified parameters for physical energy claim. |
| L11 | P1 | Fixed utility weights and price | Predeclare development-only grid and Pareto analysis, include uncertainty; freeze before fresh holdout. |
| L12 | P1 | Heuristic not global or ratio-optimal | Restricted forwarding DP proof, one-slot threshold, feasibility invariants; small exact offline reference with information advantage clearly identified. |
| L13 | P1 | Future probability factorization, fixed Markov model | Correlated channels, estimated probabilities, mismatch stress; compare model variants with fixed test settings. |
| L14 | P1 | Conditional calibration omits outages; exchangeability unproven | Report outage misses separately, warm-up/unbounded counts, chronological coverage and drift; compare partial-feedback calibration and outage prediction without claiming guaranteed coverage. |
| L15 | P1 | External receiver interval evaluations zero | Audit whether relevant to primary RIVA ranking (it uses receiver-loss utility, not interval bonus); transfer calibration by variable/unit/age using development only as separate variant, validate coverage and width on new holdout. |
| L16 | P1 | Two streams and two hydrological variables, uniform priority | Scale to heterogeneous sensors, competing deadlines and missing arrivals; evaluate fairness and deadline performance; do not invent warning labels. |
| L17 | P1 | Episode resets, short horizon, assumed availability lag | Longer continuous replay, realistic observation/communication timescales, queue/relay persistence, latency and missing-data stress. |
| L18 | P1 | Ideal spectral efficiency, simplified scalar RIS and interference | Finite blocklength/PER and propagation sensitivity; justify bandwidth, power, carrier, geometry, RIS and rate assumptions; hardware not implied. |
| L19 | P1 | Weak relay delivery and complete partitions | Examine topology diversity, retransmission and capacity; zero-capacity partition cannot be fixed by scheduler, report unavailability. |
| L20 | P1 | No measured decision runtime/memory | Benchmark same machine, warm-up, seed and workload; queue/action-count scaling and complexity decomposition. |
| L21 | P1 | Earlier forecasting work not integrated into RIVA | Keep forecasting claims separate; evaluate persistence against forecast-aware scheduling only with causal data and held-out evaluation. |
| L22 | P1 | No-error ablation changes weights | Use an isolated reconstruction-term ablation with explicitly defined weights, report sensitivity to normalization. |
| L23 | P2 | Live app only one configured monitoring point; provider dependence | Multi-station integration, stale/unavailable handling, verify authoritative station thresholds. Never infer all-clear. |
| L24 | P2 | Server messaging is not offline resilient RF; inbox retrieval not read receipt | Controlled integration tests and separately design real link transport, authenticated storage/ACKs and privacy/security assessment. |
| L25 | P2 | Alert forwarding limited to configured address; no guaranteed emergency service | Controlled delivery tests, authorized recipients, monitoring and explicit availability limitations; operational readiness requires independent validation. |
| L26 | P2 | FastAPI startup/shutdown deprecation warnings | Separate maintenance change and repeat regression; do not alter research core. |
| L27 | P2 | Frontend integration not tested | Deferred by user; preserve isolated flood-rise-dashboard branch. |
| L28 | P2 | No hardware field or production validation | Controlled SDR or other licensed/safe testbed under supervision, independent evaluation, applicable authorization; do not claim operational flood warning readiness. |

## Fresh result-file audit performed in the assistant runtime on 2026-12-11

Read and parsed all seven complete uploaded RIVA JSON files. Checked exact expected episode identity multiset, slot count and mode accounting, packet conservation, wait reason sums, finite energy bound, useful delivery count, reconstruction decomposition and bounds, relay attempt accounting, and partition zero-delivery/energy/wait invariants. No violations found. This verifies stored result consistency, not physical correctness or original inputs.

| Output | Episodes | Slots | SHA256 of uploaded bytes |
|---|---:|---:|---|
|riva_smoke_v1.json|112|2240|b897bda7239a4a0c00968b545f6bbf1bdd5cd0898734003be2f91fade27e203c|
|riva_smoke_v2.json|112|2240|b9de0acca0be65cffee45f0a250d64983574f53824d66695a74bb154e409b968|
|riva_radio_smoke_v3.json|96|1920|976948902c7403d0f5df001bb9b3288f73c59ecfb0dca76ccccabc82cccb628b|
|riva_validation_v3.json|840|16800|f00d4ccb1ead9d272a64104298677cdaf5190174a2f4ddce2c9fdf3415a0aeea|
|riva_external_validation.json|450|9000|038207463079e2e838655da8e870288a713cf94bb0274094bef0b93f0303e0de|
|riva_energy_10.json|360|7200|8dd876a5cbeb218cd63b2ed81b123650d37f07c6d6c23d3640753b1a4f217715|
|riva_energy_20.json|360|7200|9bfe7a8b148dc8d23d6c1c1030d3297be1c141de4cbfc8466b6b93b96568bcf2|
|TOTAL|2330|46600| |

External extreme: undefined delay and AoI 8/50 simplified, 7/50 full, 7/50 Greedy. All normal/severe episode means defined. Direct-mode selection in simplified normal/severe/extreme respectively OMA (700/612/333), NOMA (21/36/18), RSMA (0/15/3). OMA dominance confirmed by recomputing raw episode sums.

## Execution order
1. Preserve reproducibility inputs and report failure-aware metrics (L06, L08).
2. Capacity-gap and controlled factorial/mode experiments (L01–L03); pre-register design on development only.
3. Strengthen statistical evidence and independent geographic/temporal holdout (L04–L05).
4. Mathematical proofs, sensitivity, stronger references and robustness (L11–L22).
5. Verify literature and patent prior art in parallel; restrict claims to observed evidence (L07).
6. Physical validation/modeling when facilities or reliable traces available (L09–L10, L18, L28).
7. Write journal manuscript with limitations explicit. Frontend and operational application work deferred.

Status: result-file consistency verified; all other closure criteria require evidence. No change to source algorithm or frontend. The preliminary references in older notes should be independently verified; no claim of a systematic literature or patent review in this audit.
