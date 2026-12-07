# FLOOD-RISE core validation

The main branch is unchanged. The energy-constrained historical environment is on flood-rise-v2. No frontend changes are required.

## Tests

    python -m pytest tests/test_historical_queued_rise.py tests/test_energy_historical_rise.py tests/test_receiver_uncertainty.py -v
    python -m pytest -q

## Smoke test (use a fresh output directory)

    python train_flood_rise.py --historical-csv datasets/reference/observations.csv --energy-budget 40 --episodes 4 --eval-episodes 4 --steps 20 --quantiles 7 --batch-size 16 --output outputs/core_smoke_v1

## Paired benchmark

    python benchmark_energy_rise.py --input datasets/reference/observations.csv --scenarios normal severe extreme --seeds 1 --train-episodes 4 --eval-episodes 4 --steps 20 --quantiles 7 --batch-size 16 --output core_benchmark_smoke.json

For research-grade evaluation, freeze the configuration on development data and run independently held-out periods and stations. Use at least 10 independent paired seeds; this can take substantial compute. The default 3-seed benchmark is exploratory. Keep all JSON results and config files. The 80/20 availability-time split is not a new independent test if that same dataset has already been examined in prior experiments.

## Interpretation

- Hard per-episode budget on normalized incremental communication energy (not joules). WAIT has no incremental communication cost; standby energy is excluded.
- Full-packet historical observation arrivals use assumed availability delays. Wireless channel and access rates are simulated.
- The energy-enabled run fits empirical age-bucketed persistence residual intervals on development observations only. Receiver estimates require knowledge available at the target time. Unavailable intervals receive no uncertainty bonus. Finite interval coverage is reported only for delivered observations with eligible causal estimates; this selected subset is not population coverage. Current-value innovation is used when a causal forecast is unavailable. The no-uncertainty greedy ablation changes scheduling weights only.
- Fixed and greedy policies share the same receiver scheduler as the learned policies. FIFO and AoI greedy ablations change only scheduler score. Mean QR-DQN disables the urgency-dependent lower-tail criterion; it still uses the same state, mask and reward.
- Paired bootstrap intervals are seed-cluster intervals. Small seed counts cannot support strong statistical claims. The benchmark does not yet include standalone DQN or matched tabular Q.
- Cooperative message-level stress testing remains a separate abstraction; do not present it as part of the physical-layer resource optimizer.
- No emergency-grade reliability, field energy savings or algorithmic superiority is established without independent evidence.

FLOOD-SHIELD remains separate. Frontend work is deferred until core evidence is validated.
