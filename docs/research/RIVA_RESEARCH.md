# RIVA candidate v1 (FLOOD-RISE V4)

Working name: Receiver Information Value with Anticipatory Relay Allocation.
This is a new candidate implementation in this project, not a claim of
scientific novelty, patentability, or a new fundamental RL algorithm.

## Objective and policy

At slot t let x_k be the latest released (source-available) measured value
of series k, y_k the receiver's most recently delivered value, and s_k a
positive scale fitted only on development data. Define bounded reconstruction
loss L(x,y;s) = min(1, |x-y|/s), with L(x,missing;s) = 1.
For a candidate newer than y's measurement, use

    U(p) = 0.2 + 0.3 * freshness_gain(p)
                + 0.5 * [L(x,y;s) - L(x,p.value;s)]

Freshness gain is 1 for first delivery and otherwise clipped timestamp
advance divided by 300 minutes. Stale and duplicate packets receive zero.
The change in loss may be negative; this is not a forecast of future
hydrological truth. Latest released readings are visible at the source;
the receiver is not given those readings until successful delivery.

Rank queued candidates by U with deadline/id tie breaks, retaining two
distinct series for direct service and separate eligible upload/forward
candidates. Existing V4 masks and energy accounting remain binding.

For each eligible direct action score

    J_direct = sum over robust-eligible streams of p_hat(mode,stream)*U(packet)
               - lambda * direct_cost

where p_hat is Beta(1,1)-smoothed success frequency from past selected,
robust-eligible direct transmissions within the episode. No future truth
or current true channel measurements are accessed by the policy.

For a forward action score p_hat_forward*U - lambda*c_forward.
For an upload action score p_hat_upload*V_buffer(h-1,b-c_upload)
- lambda*c_upload, where V_buffer is the single-packet finite-horizon
relay continuation value from relay_continuation.py, computed conditional
on success of the upload. It does not award immediate receiver delivery
for upload; failed uploads cost energy. V_buffer permits future retries
within deadline and budget. Remaining episode horizon also limits h.

Relay probabilities are model-informed: known synthetic Markov outage and
recovery parameters propagate the delayed observed link state into marginal
success forecasts, multiplied by the assumed packet success conditional on
link-up. The marginal DP approximation treats future attempts as independent,
does not anticipate competition among packets or future observation updates,
and relaxes future feasibility masks. The actual current action always obeys
the existing V4 feasibility mask. This is a receding-horizon heuristic, not
a global optimality proof. No hardware inference or independent probability
calibration is claimed. The default fixed price lambda=0.025 is a design
choice, not a tuned optimum.

Choose the highest positive index among feasible actions, else WAIT. Lower
energy breaks positive ties. Ranking takes O(Q log Q) for Q queue entries;
direct action evaluation takes O(A) after the vectorized rate calculation;
the single-packet continuation DP takes at most O(HB) time and memory for
horizon H and integer budget ticks B (0.05 normalized energy units).
The worst-case bounds assume constant-cost access-rate evaluation. The
planner is deterministic given observations and feedback and needs no neural
training. It is not an RL convergence result.

## Metric and fair comparison

Every policy uses RivaEnvironment, which evaluates the same receiver
reconstruction loss against each series' latest source-available reading
at the start of a slot, after the slot's delivery decision. Missing series
whose source readings have already been released incur loss 1. The
denominator includes all released reference series at each slot, not only
successful deliveries. Conditional known-value loss and missing fraction
are reported separately. This is a bounded normalized loss, not raw MAE
in physical units. It is an information reconstruction proxy.

Matched ablations:
- riva_no_lookahead: replace future retry DP with a next-slot two-hop
  probability approximation, retaining the same candidate ranking.
- riva_no_error: replace utility with 0.4 + 0.6*freshness_gain for newer
  packets, retaining retry planning. Utility weights differ, so this is
  an objective ablation, not a perfect single-coefficient isolation.
- greedy, fifo_greedy, aoi_greedy, no_uncertainty_greedy: existing V4
  references. The last disables the receiver scoring uncertainty term,
  not the channel feasibility mask.
- optional learned policies: flood_rise, qr_dqn, dqn, tabular_q,
  no_relay_rise, single_stream_rise.

## Validation commands (PowerShell)

    python -m pytest tests/test_relay_continuation.py tests/test_riva_policy.py -v
    python -m pytest tests/ -q
    python -m experiments.benchmark_riva --input datasets/reference/observations.csv --scenarios normal severe extreme partition --seeds 1 --eval-episodes 4 --steps 20 --energy-budget 40 --output riva_smoke_v1.json

Default benchmark evaluates seven non-learning policies, so no expensive
training is performed. Old benchmark files and V4 benchmark CLI are untouched.

After smoke and invariants pass, use matched 40-slot development experiments:

    foreach ($b in @(10,20,40)) {
        python -m experiments.benchmark_riva --input datasets/reference/observations.csv --scenarios normal severe extreme partition --seeds 3 --eval-episodes 20 --steps 40 --energy-budget $b --output "riva_dev_budget_${b}.json"
    }

Optional matched RL comparison (costly, separate run):

    python -m experiments.benchmark_riva --input datasets/reference/observations.csv --scenarios normal severe extreme --seeds 3 --eval-episodes 20 --train-episodes 100 --steps 40 --quantiles 21 --batch-size 64 --energy-budget 40 --policies riva greedy aoi_greedy fifo_greedy dqn qr_dqn flood_rise --output riva_rl_comparison.json

Results report per-episode metrics, scenario summaries and paired seed
bootstrap differences. With three seeds the intervals are exploratory,
not strong statistical evidence. Compare reconstruction loss, useful
delivery, missing fraction, freshness, and energy together; a lower
conditional loss alone may be explained by selective delivery.
Before final evaluation freeze weights, energy price and settings; use
independent historical data via --test-input and more independent seeds.
Record all runs including negative results. Do not use held-out results
to tune a final test claim.

## Outstanding

Actual regression execution, development tuning, independent evaluation,
causal probability calibration, mathematical novelty comparison, and legal
prior-art/patentability review remain. Simulation channels, known model
parameters, normalized energy, perfect feedback and simplified two-stream
radio do not establish operational flood-alert reliability.
