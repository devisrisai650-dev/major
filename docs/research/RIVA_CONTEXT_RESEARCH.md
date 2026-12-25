# RIVA contextual feedback — research hypothesis (2026-12-11)

Frozen baseline remains flood-rise-v2; frontend deferred. This branch adds an experiment, not a claimed improved final algorithm or guaranteed publication.

## Literature scope and limitations

Read system model and relevant method sections of Gu et al. arXiv:2007.02531v2 (PDF text available; screenshot request failed); Tzortzis et al. arXiv:2505.01132v1; Ayan et al. arXiv:2507.05042v1; Tran et al. arXiv:2601.21482v1 (abstract and section outline accessible). Other papers below were screened from abstracts/indexed extracts; publisher access blocked some full texts. No claim to have read all publications or established first-in-literature priority.

- Gu et al., https://arxiv.org/abs/2007.02531 : CMDP and DTR on source-relay-destination with no direct path, generate-at-will, single buffered update, fixed hop probabilities and error-free immediate feedback. RIVA has competing direct/relay actions and historical releases, but no equivalent global CMDP guarantee.
- Tzortzis et al., https://arxiv.org/html/2505.01132v1 : POMDP for Kalman remote estimation, HARQ and ACK-based partial CSI. RIVA uses bounded measurement loss and no HARQ model; it still assumes full simulated matrix feedback for SNR calibration. Not a replacement for belief-state optimization.
- Ayan et al., https://arxiv.org/html/2507.05042v1 : explicit CSI acquisition vs data transmission trade-off, finite-state Markov channel. RIVA does not charge pilot/probe slots; limitation open.
- Tran et al., https://arxiv.org/html/2601.21482v1 : information-per-energy and delay-aware PPO scheduling with estimation/stability analysis; RIVA lacks comparable physical energy and stability model.
- https://doi.org/10.3390/s20041073 : finite-horizon energy-constrained sensor/relay power scheduling and estimation covariance. RIVA has hard energy mask but heuristic rather than optimal power schedule.
- https://doi.org/10.3390/e23121572 : AoII under imperfect CSI; state/action scaling issue. RIVA uses numerical reconstruction and fixed action set; larger network scalability unproven.
- https://ieeexplore.ieee.org/document/11028889/ : semantic compression, channel truncation and allocation under imperfect CSI; RIVA does not optimize compression.
- https://ieeexplore.ieee.org/abstract/document/10384193 : VoI triggering under delay/loss; RIVA has causal receiver utility but independent benchmarking incomplete.
- https://arxiv.org/abs/2212.07775 : conformal wireless model calibration established. RIVA conditional residual quantile excludes outages, no new guarantee.
- https://arxiv.org/abs/2310.15705 : learning-based accuracy/freshness scheduling with unknown success probabilities. Learning reliability is not new.
- https://arxiv.org/abs/2611.39560 : nonstationary unknown channel rates and AoI regret (recent preprint, abstract only).
- https://www.mdpi.com/1424-8220/26/22/7205 : world-model allocation with delayed feedback (indexed excerpt only). Action-conditioned modelling is not new.

Patent search distinct: US20220191881A1 / WO2020227854A1 and EP3966972B1 concern ACK/NACK-driven SINR distributions and MCS adaptation; US20050286440A1 concerns rate threshold adaptation from acknowledgments and signal margin. These are material overlaps with generic feedback adaptation. The new candidate is not asserted patentable; further independent claims/families and academic full texts are required.

## Candidate mechanism
Old RIVA shares one Beta-smoothed success frequency across all OMA allocations for a given stream, mixing full-slot single-link and interior dual-link cases. Test a context of mode, single-slot allocation flag, stream, and normalized robust rate slack (bins <.5, .5–2, >=2). For each robust-eligible attempted stream, record success/failure only after the slot. Let p_pool=(s_pool+1)/(n_pool+2), p_ctx=(s_ctx+4*p_pool)/(n_ctx+4). 128-attempt deque per pool/context; reset each episode exactly as frozen mode feedback. No extra true CSI, new channel observations, or learned future hydrology. Shrinkage is heuristic, not a confidence guarantee or independent Bayesian prior. Outages resulting in failed selected attempts are counted, but stale observed outages still mask feasible actual actions. Full simulated matrix feedback remains inherited. No exploration guarantees or counterfactual labels; selection bias and sparse context samples remain. Utility, relay score, cost, masks and all radio physics unchanged.

## Prespecified comparison
Primary: normalized receiver reconstruction loss including missing-value penalty. Secondary: useful delivery, energy/useful, missing fraction, defined/undefined delay and AoI, and selected-stream prequential Brier scores. Compare contextual and pooled prediction on the SAME realized selected outcomes within each policy (not population calibration). Pair seeds; compare independent policies on same V3 environment. Use frozen_riva for exact mechanism ablation; greedy_v3; aoi_index (freshness-only common-index adaptation); voi_index (loss-reduction-only common-index adaptation); qr_dqn_v3 (existing MeanQuantile agent on V3, training on development only; existing simulator reward, not identical objective). AoI and VoI are common-platform adaptations, not exact reproductions of DTR or Wang/Hirche. Full external tests only after development analysis and protocol freeze; do not tune on existing external station. Candidate acceptance: improvement in reconstruction loss on severe held-out tests without >1 percentage point useful delivery reduction, also inspect extreme and normal, paired intervals and energy. 10% relative loss improvement is a target, not evidence or a reason to suppress negative results. Larger independent replay sites/windows and measured RF remain open.

## Run
    python -m pytest tests/test_riva_context_feedback.py -q
    python -m experiments.benchmark_riva_context --input datasets/reference/observations.csv --scenarios normal severe extreme partition --seeds 1 --eval-episodes 4 --steps 20 --energy-budget 20 --output riva_context_smoke.json

80 episodes, 1600 slots, five policies. QR-DQN opt-in later using --policies context_riva frozen_riva greedy_v3 aoi_index voi_index qr_dqn_v3. Do not confuse development smoke with external evidence. New runner writes input SHA256, commit, dirty status, versions, raw rows, summary and paired differences; output exclusive. Tests have not been executed in assistant environment. No improved performance claims until execution. Preserve original results.
