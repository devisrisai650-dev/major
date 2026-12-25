# FLOOD-RISE core validation

The core remains on flood-rise-v2. Main and frontend are unchanged. Use the
project virtual environment and a fresh output directory or filename.

## Regression

    python -m pytest -q

Focused tests:

    python -m pytest tests/test_historical_queued_rise.py tests/test_energy_historical_rise.py tests/test_receiver_uncertainty.py tests/test_cooperative_historical_rise.py tests/test_vectorized_access.py tests/test_external_history.py tests/test_usgs_continuous.py -v

## Quick integrated training

    python -m experiments.train_flood_rise --historical-csv datasets/reference/observations.csv --energy-budget 40 --cooperative --episodes 4 --eval-episodes 4 --steps 20 --quantiles 7 --batch-size 16 --output outputs/core_cooperative_smoke

## Quick comparison

    python -m experiments.benchmark_energy_rise --input datasets/reference/observations.csv --scenarios normal severe extreme partition --seeds 1 --train-episodes 4 --eval-episodes 4 --steps 20 --quantiles 7 --batch-size 16 --output core_benchmark_v3_smoke.json

The comparison includes fixed, greedy, FIFO-greedy, AoI-greedy, no-uncertainty
greedy, tabular Q, Double DQN, mean-return QR-DQN, no-relay FLOOD-RISE,
and full FLOOD-RISE. The single-seed smoke has no confidence interval.
Do not claim superiority from this run.

## Independent evaluation

    python -m experiments.benchmark_energy_rise --input datasets/reference/observations.csv --test-input datasets/independent/observations.csv --seeds 10 --train-episodes 200 --eval-episodes 40 --steps 40 --quantiles 51 --batch-size 64 --energy-budget 40 --output core_final_independent.json

Supply a real independent CSV in the same replay schema first. For shared
series the evaluation observations must follow development observations.
For unseen stations, the normalization scale transfers from matching
development variable/unit only. No station-specific receiver interval is
invented for an unseen station. Freeze hyperparameters before inspecting
the final holdout. Ten seeds are a starting design, not a guarantee of
statistical power. Large experiments can take substantial compute.

## Continuous observations

    python -m experiments.usgs_continuous --site USGS-08176500 --db usgs.sqlite --poll-seconds 60

The collector validates station and source units, writes to SQLite, and
continues after transient source failure. Latest-only polling does not
backfill missed samples. Existing historical files need unit-provenance
verification before use. The collector does not generate warnings or
operate real radios.

## Interpretation and remaining limits

- The historical receiver utility, hard incremental energy budget,
  adaptive access modes and two-hop relay actions share one RL environment.
- A relay upload is not delivery; source and relay buffer state persists
  through temporary outages within an episode, until delivery or deadline.
  The relay buffer is not durable across process failure or episode reset.
- The synthetic relay uses separate Markov links and per-slot decoding
  outcomes, sharing scenario settings with the simulated RIS links.
  It assumes perfect slot feedback and does not model actual radio ACK
  loss, RF interference, hardware energy or emergency-grade reliability.
- WAIT has no incremental communication cost. Standby energy is excluded.
  All energy costs are assumptions, not joules or device measurements.
- Empirical receiver intervals are fitted on development observations only.
  Conditional or population-wide coverage is not guaranteed; measured
  coverage is restricted to eligible delivered observations.
- The direct action mask uses batched spectral efficiency calculations.
  Numerical parity tests are included; speedup is not established.
- The tabular baseline discretizes the observable state and does not
  have the full neural state resolution. All policies share arrival,
  channel and relay random traces per evaluation seed. The fixed policy
  intentionally uses only its fixed direct action.
- Historical replay arrivals use assumed availability times. Live
  observations and official warnings remain separate from simulated
  radio control. Real CSI and suitable hardware are prerequisites for
  claiming operational radio optimization.
- Independent experimental results, field calibration, security and
  deployment validation, and prior-art novelty evidence remain necessary.

FLOOD-SHIELD stays separate. No frontend work was included.
