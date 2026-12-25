# RIVA final research gate — 2026-12-11

No further open-ended algorithm search. Proposed paper candidate: existing simplified RivaSlotPolicy (lookahead=False), with the already evaluated zero-margin startup treatment. Original frozen V3 and negative extensions remain unchanged. Not a first-in-literature or patentability conclusion.

## Evidence rechecked from actual uploaded JSON bytes

Parsed 11 result reports in the current runtime: riva_context_multiseed.json (540 episodes), riva_context_smoke.json (80), riva_energy_10.json (360), riva_startup_potomac.json (750), riva_mask_ablation.json (360), riva_startup_validation.json (750), riva_costed_feedback_smoke.json (64), riva_energy_20.json (360), riva_v3_capacity_audit.json (120), Pasted text(9).txt (840, V3 validation), Pasted text(10).txt (450, external validation). Total 4674 episodes, 93480 slots. Checked duplicate episode identities, packet conservation, useful <= delivered, energy range, mode counts, reconstruction decomposition and bounds, partition zero delivery/energy/wait, and report energy accounting where present. Zero violations of these specific checks. This is not a rerun, not independent trials pooled for inference, and not a proof of model validity. The raw CSVs and clean reproduction are still missing. The reports include repeated seeds and different experimental designs; do not pool them as independent evidence.

Potomac report SHA256 992c7fbd65a91305f2b3d8593c2e0ec0e5694cd2b2811637eb320bd4cf37aa08. Startup reference report SHA256 a04ad27bc7bd9aa890a14322d2e0d43af5c06876bdc400525e5cfeec282c7197. Costed feedback smoke SHA256 f29d345f5d83ae30c6e7ed8c37ca2f914006d2b9479e466856dea33dc37474ed. Recomputed paired seed differences show Potomac cold RIVA improves useful delivery versus frozen in all 5 seeds in each scenario; severe and extreme loss better than cold Greedy in all 5 seeds. Cold AoI normal and extreme delivery equal per seed, severe delivery better in all 5. Do not imply universal superiority. Value gate did not outperform startup-only on the one-seed smoke; do not tune further.

## Academic and patent screens (separate)

Academic method comparison is in RIVA_JOURNAL_DRAFT.md. New search on direct/relay freshness, remote estimation under energy constraints and conformal startup confirms substantial overlap with existing methods. Read accessible system-model sections of arXiv:2203.05656 and arXiv:2107.01833; other accessible records are abstracts or indexed extracts. Some full text requests failed. Specific RIVA common index is a candidate distinction, not proof of unprecedented novelty. Search terms: wireless remote estimation value of information direct relay scheduling expected transmission slots energy; age of information opportunistic direct relay scheduling energy; conformal prediction wireless channel calibration cold start infinite quantile.

Separate patent search using age-of-information relay/energy scheduling and wireless calibration terms:
- CN115622603A: IRS/relay AoI optimization; important overlap with RIS plus relay plus freshness, not a novel architectural combination by itself. https://patents.google.com/patent/CN115622603A/en
- CN119729546B: industrial wireless AoI-energy scheduling with deadline constraints and DRL. https://patents.google.com/patent/CN119729546B/en
- US20230179529A1: communication coordination based on data validity. https://patents.google.com/patent/US20230179529A1/en
- US20260197803A1: mode/channel/power allocation in energy-harvesting networks with AoI constraints. https://patents.google.com/patent/US20260197803A1/en
- WO2026007152A1: time-slot/channel scheduling for AoI through conflict graphs. https://patents.google.com/patent/WO2026007152A1/en
- CN112911555A: expected age and link activation using link success probabilities. https://patents.google.com/patent/CN112911555A/en

These are indexed descriptions; claim-page retrieval was blocked for some. No definitive claim chart, family/priority search or FTO opinion. Do not file a patent or assert patent novelty based on this screen. Consult mentor and qualified patent professional if relevant.

## One consolidated validation

benchmark_riva_final.py and tests/test_riva_final.py are committed, not executed in assistant runtime. Same cold-start mask across RIVA, unnormalized index, Greedy, AoI adaptation and QR-DQN; OMA-only explicitly restricts radio actions. The unnormalized RivaPolicy uses the same one-forward-slot value without dividing by occupied slots. QR-DQN has limited development-only training, existing reward, no convergence guarantee. This does not reproduce published algorithms exactly. Test suite and new final experiment required before claiming their results. No hardware claims. No retuning after final evaluation; negative results are acceptable.

Run from the research branch with existing environment:
    python -m pytest tests/ -q
    python -m experiments.benchmark_riva_final --input datasets/reference/observations.csv --seed-start 14 --seeds 20 --episodes 10 --train-episodes 300 --steps 20 --energy-budget 20 --output riva_final_matched.json

Default 3 scenarios x 6 policies x 20 seeds x 10 episodes = 3600 evaluation episodes, 72000 evaluation slots; QR-DQN training 18000 episodes. New simulator seeds on the already inspected reference holdout, not untouched hydrological evaluation. For the shortest non-RL isolated mechanism check use --policies riva unnormalized greedy aoi oma_only, but label it a reduced experiment and do not claim a new matched QR-DQN comparison. Final results and reproducibility details must be inserted in draft before submission. For a fresh independent holdout use a new verified dataset, never retune on it. Existing Potomac evidence can be reported separately.

## Scope and remaining gates

- Restricted one-slot threshold, complexity and calibration sample-count explanation: documented.
- Stored-result consistency: checked, with exact scope above.
- Geographic external evaluation: reported; metadata/raw CSV verification remains.
- Matched cold-start evaluation: completed; isolated index and access ablations and same-mask QR-DQN comparison implemented, execution pending.
- Academic novelty: bounded candidate, not confirmed as first-ever; full text and exact comparator coverage incomplete.
- Mathematical global optimality: not claimed.
- Physical RF/energy validation: unavailable; explicit simulation-only paper scope, not closed.
- Clean reproducibility: preserve uncommitted changes; capture a clean checkout, exact input hashes/metadata, runtime and dependency lock, and verify a rerun.
- Manuscript: working draft created, final results, journal selection, author details, bibliography formatting and mentor review pending.
- Frontend/deployment: out of scope.


## Final benchmark disposition — 2026-12-12 (supersedes earlier execution-pending status)

Completed stored-result audit of riva_final_matched.json (SHA256 3c00baa27625538dd46186fc5f91057c79e55bf7f4a06e8d959401c7a55b2223), 3600 episodes, 72000 slots, 143496 arrivals, zero violations in specified checks. All 18 group metric checks and all 75 paired bootstrap differences/intervals recomputed and matched. See updated RIVA_JOURNAL_DRAFT.md for full numbers and limitations. Normalization changes four normal episode records, zero severe/extreme records; +9 normal useful deliveries only. AoI remains competitive; no consistent pooled reconstruction benefit established for adaptive access relative to OMA-only. Retain RIVA as studied algorithm; manuscript reframed to empirical startup/capacity diagnosis and matched scheduler trade-offs. No further exploratory algorithm tuning. Final planned comparison complete; clean reproduction, full-text novelty and publication fit review, exact data provenance, current regression output, authors and final formatting still pending. Physical validation deferred, with simulation-only scope explicit. Training budget is recorded but training traces not supplied. No claim of first-ever novelty or guaranteed acceptance.
