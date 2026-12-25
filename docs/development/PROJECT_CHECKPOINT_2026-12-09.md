# FLOOD-RISE / RIVA research checkpoint — 2026-12-09

Repository: devisrisai650-dev/major, branch flood-rise-v2. Keep main unchanged.
Local workflow: Windows PowerShell, D:\FloodAI\part1, existing Python virtual environment.
Goal: deliver useful, fresh flood-monitoring information under degraded communication and energy constraints. Not flood prevention or a validated emergency-alert system. Complete and validate the core before redesigning frontend or writing final journal claims.

## Work completed

- Historical USGS observation ingestion, chronological replay, unit validation, persistence and adaptive FADE forecasting experiments.
- Synthetic time-varying RIS channel, OMA/NOMA/RSMA resource selection, queue and deadline handling, adaptive conformal SNR mask, receiver uncertainty and information score.
- Normalized incremental energy budget and cooperative two-hop store-and-forward relay with separate upload and delivery accounting (V3).
- V4 multi-packet scheduling, two distinct measurement series per direct slot, independent relay candidate selection, physical-time deadlines and extensive diagnostics.
- Fixed, Greedy, FIFO, AoI, tabular Q, Double DQN, QR-DQN and matched ablations.
- RIVA V1 (riva_policy.py, relay_continuation.py, benchmark_riva.py): causal reconstruction-loss-aware packet utility, online direct success feedback, known-model relay forecasts and finite-horizon forwarding continuation value.
- RIVA V2 (riva_slot_policy.py): divide the expected net upload value by expected occupied transmission slots, accounting for subsequent forwarding attempts. V1 remains available.
- Offline channel-capacity audit (audit_channel_capacity.py and tests/test_channel_capacity_audit.py), committed but audit results not yet supplied.
- Separate prototype live gauge dashboard, official-warning integration and authenticated messaging: real network/SMTP/hardware operation not established; defer frontend work until core freeze.

## Experimental evidence

Values below are reported aggregate benchmark values; they are not a new independent execution or full regression certification.

Extended V4: 3 seeds, 100 training episodes for learned policies, 20 evaluation episodes per seed, 40 slots, budget 40, normal/severe/extreme scenarios. FLOOD-RISE useful delivery 53.958%, 1.396%, 0.0625%; Greedy 57.958%, 3.25%, 0.2917%. Multi-packet FLOOD-RISE versus single-stream normal 53.958% vs 24.625%, normalized energy per useful delivery 0.8372 vs 1.4724. Existing distributional RL is not the strongest delivery policy.

RIVA smoke V1/V2: 1 seed, 4 episodes per scenario, 20 slots, 160 arrivals per policy/scenario, budget 40 per episode, same historical evaluation segment. No neural training required.

| Scenario | Greedy useful delivery | RIVA V1 | RIVA V2 |
|---|---:|---:|---:|
| Normal | 56.25% | 29.375% | 57.5% |
| Severe | 3.125% | 3.75% | 3.75% |
| Extreme | 0.625% | 0.625% | 0.625% |
| Partition | 0% | 0% | 0% |

Normal V2 delivered 92 useful packets vs Greedy 90 and V1 47. V2 energy/useful delivery 1.11913 vs Greedy 1.14667; reconstruction loss 0.06908 vs 0.07545. Relay attempts V1 73/80, V2 33/80, Greedy 24/80. V2 normal delay and AoI slightly worse than Greedy, so no claim of universal superiority. Severe V2 delivered six vs Greedy five; energy/useful 7.5083 vs 9.49 and reconstruction loss 0.48221 vs 0.55721. Severe V2 had 35 relay attempts, 28 observed-link/rate waits, 14 uncertainty waits, 3 policy waits, zero direct transmissions. Absolute delivery remains poor. Extreme V2 and Greedy each delivered one packet; complete partition both zero. Single seed cannot establish statistical superiority.

The reference dataset evaluation segment has already informed design; treat it as development evidence, not a frozen independent test. Extended V4 versus smoke also differs in horizon and energy per slot; do not attribute changes solely to training.

## Candidate novelty, not established priority

RIVA uses the bounded normalized receiver reconstruction loss (missing = 1), freshness gain, and a finite-horizon relay continuation planner. Upload index:

    J_upload = (p_upload * V_buffer - lambda * c_upload) /
               (1 + p_upload * E[number of forward attempts])

The specific cross-mode receiver-centric index and integration are candidate contributions. Dynamic programming, AoI, conformal prediction, RIS, OMA/NOMA/RSMA, cooperative relaying, QR-DQN, CVaR, and adaptive forecasting methods are established techniques. RIVA is a deterministic heuristic using causal inputs and a relaxed forecast of future link outcomes, not a new fundamental RL algorithm or globally optimal solution. Novelty, patentability, real-world reliability and independent validation remain unestablished.

## Immediate gate: channel audit

Run in the existing checkout:

    git pull origin flood-rise-v2
    python -m pytest tests/test_channel_capacity_audit.py -q
    python -m experiments.audit_channel_capacity --input datasets/reference/observations.csv --scenarios normal severe extreme partition --seeds 1 --episodes 4 --steps 20 --energy-budget 40 --output channel_capacity_audit_v1.json

If output exists, use the existing file rather than overwriting or rerunning it. Share the audit summary or JSON and test output. The audit is an optimistic relaxed bound, not an achievable policy, using privileged simulated traces offline only.

Interpret differences between truth, delayed-observed and robust capacities. Check hypothetical single-link slots and residual magnitude. Existing direct access requires two available links, even when one payload could be sufficient. Existing conformal radius is a matrix-wide maximum residual that can be dominated by availability transitions. Relay requires separate successful upload and forward slots.

## Accelerated remaining plan

1. Inspect audit and test results. If justified, implement opt-in single-link fallback with consistent rate/cost models for all policies and availability-aware link-specific calibration fitted causally, preserving V2 comparison. Distinguish link-state prediction from SNR residual calibration. Do not remove safety constraints or tune away difficult scenarios to improve results.
2. Run fast matched non-learning smoke comparisons, then multi-seed energy budget sensitivity and ablations. Add a representative moderate scenario and capacity ceilings; evaluate reconstruction loss, coverage, delivery, freshness, energy and critical information separately. Avoid repeating expensive RL training unless a specific research question requires it.
3. Freeze algorithm/weights and validate on independent historical data and additional seeds. Document normalized energy, simulated radio, perfect feedback and full CSI calibration limitations. A real deployment needs hardware measurements, appropriate emergency-service standards and domain validation.
4. Systematic literature and prior-art review; state only demonstrated differences and theoretical guarantees. Investigate a new RL mechanism only if there is a concrete remaining gap, not just to claim invention.
5. Full regression suite, core freeze, frontend improvements and journal manuscript.

Regression files are committed; full current suite execution and audit results are not confirmed here. No guarantee of novelty or performance. Preserve all results, including negative outcomes.
