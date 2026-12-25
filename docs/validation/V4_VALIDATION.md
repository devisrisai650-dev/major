# FLOOD-RISE V4 development validation

V3 remains the default benchmark. V4 is opt-in via --multi-packet.
Do not overwrite previous results. Use the existing environment and branch.

## Regression tests

    python -m pytest tests/test_multi_packet_rise.py -v
    python -m pytest tests/ -q

## Matched V3 smoke settings

    python -m experiments.benchmark_energy_rise --multi-packet --input datasets/reference/observations.csv --scenarios normal severe extreme partition --seeds 1 --train-episodes 4 --eval-episodes 4 --steps 20 --quantiles 7 --batch-size 16 --energy-budget 40 --output core_benchmark_v4_smoke.json

The V4 run adds an eleventh policy: single_stream_rise, which uses the same
V4 scheduler, state feature positions, relay and cost model but disables the
second payload. All policies share paired seeds within a scenario. Direct
transmission may deliver up to two distinct series per slot. Relay upload and
forward select eligible queue entries separately. Upload is not delivery.

The old V3 benchmark remains available by omitting --multi-packet, but the
V4 and V3 greedy rules and scheduling differ. The within-V4 single-stream
ablation is the cleaner comparison of stream count.

## Diagnostics

- wait_empty: no queued packet.
- wait_partition: configured complete partition with a queued packet.
- wait_observed_link_or_rate: no non-wait action feasible from delayed observations
  and relay eligibility; not evidence of true instantaneous outage.
- wait_uncertainty_mask: a raw observed action exists, but all non-wait actions
  are rejected by the uncertainty-aware mask.
- wait_energy_budget: robust non-wait actions exist but are unaffordable,
  including the minimum two-hop budget for uploading.
- wait_policy_wait: the policy chooses wait even though a feasible non-wait action exists.

Wait reasons sum to wait slots. Feasibility counts are nested; delivery per
slot counts actual packets and may exceed one, whereas delivery is the fraction
of slots with at least one delivery. Packet delivery ratio uses arrivals.
The pending count includes arrivals whose deadlines extend past the horizon.
No result from one seed establishes superiority.

## After the smoke passes

Compare tighter energy budgets (10, 20, 40 units) with identical seeds,
episodes and communication-slot duration. A separate slot-duration sensitivity
run can use --slot-minutes 5 --steps 60 for the same 300-minute horizon
as 15-minute slots and 20 steps. The deadline stays 120 minutes and the
freshness scale stays 300 minutes. However, the synthetic channel and relay
transition probabilities are per slot, so changing slot duration also changes
effective channel dynamics. Report it as model sensitivity, not a controlled
measurement of physical time or energy efficiency. Windows sampled on a finer
grid may differ from the 15-minute run.

Only after checking smoke results should development training be extended
and independent data collected for the final frozen evaluation.

## Boundaries

This is a logical two-stream scalar radio abstraction; the receiver entries
represent distinct measurement series, not physical independently instrumented
radio users. Energy cost is normalized per resource slot and includes no
measured extra encoding cost for the second payload. The relay remains a
synthetic Markov two-hop link with ideal feedback and in-episode buffering.
No physical deployment, guaranteed flood notification or calibrated hardware
energy claim is supported. No frontend changes.
