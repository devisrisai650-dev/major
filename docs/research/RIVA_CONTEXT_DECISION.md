# Contextual RIVA decision and V3 capacity diagnostic

2026-12-11. Source report riva_context_multiseed.json, SHA256 f8673d8ff244c7bfa7176046b7911959eca48a6affb03abc3e53f65b595fa5e2. Input CSV SHA256 2090c7986bc67936ce1686e16a80c6d32b3e6b943ccd4294f8682ce0883c5c8a. Source commit 1c3fcbeef087742c486e5fac2ce991aa22564f09, dirty working tree recorded. Complete JSON parsed: 540 distinct expected episodes, 10800 slots, six policies, seeds 0–2, ten episodes per seed/scenario/policy, 20 slots, budget 20. Zero observed violations of identity, slot accounting, packet conservation, energy bound, useful count, wait, reconstruction decomposition, relay accounting or Brier bounds. No partition scenario in this file. QR-DQN trained with configured 100 episodes per seed/scenario; no training trace in report.

| Scenario | Context useful | Frozen useful | Context reconstruction | Frozen reconstruction | Context energy/useful | Frozen energy/useful |
|---|---:|---:|---:|---:|---:|---:|
|normal|853/1200|869/1200|.010453065|.010367816|.682966|.667491|
|severe|412/1200|416/1200|.051309387|.051312261|1.393908|1.359615|
|extreme|112/1200|112/1200|.229007663|.228955939|2.532143|2.491518|

Context vs pooled Brier evaluated on same selected outcomes: normal .031345/.044305; severe .265719/.256968; extreme .308752/.286698. No meaningful reconstruction gain; contextual delivery lower in all three normal paired seeds, lower in two severe seeds and equal in third; equal extreme. Energy/useful worse in all aggregate scenarios. Do not promote contextual feedback. Retain frozen simplified RIVA. Negative results are valuable and not evidence against all possible contextual models.

Matched QR-DQN useful delivery normal/severe/extreme 40.6667/28/8%, reconstruction .151315/.123144/.370893. Limited training and existing different reward, no convergence evidence. AoI index severe 419 vs frozen 416 useful, reconstruction .051390 vs .051312; Greedy severe reconstruction .045037 is better than both. VoI index low traffic under chosen energy price; not an exact published method, needs scale/price sensitivity. No universal superiority or verified scientific novelty.

## Next: V3 optimistic recorded-trace capacity analysis

audit_riva_v3_capacity.py records radio opportunities BEFORE each slot of actual frozen RIVA episodes, computes three nested offline bounds with a minimum-cost DP over abstract relay buffer and cumulative delivered count. One action/slot, two streams max, relay upload before forward, energy in integer hundredths, mode-specific minimum cost ignoring RIS switches, total arrivals cap. Relaxes packet identities, deadlines, release timing, queue restrictions, useful/obsolete distinction, future information; no physical guarantee. Recorded trace conditional, not an exact achievable optimal policy, and residual gap cannot be assigned solely to scheduler regret. No oracle agent. Truth, observed-action and robust-action ceilings differ by masks; actual outcomes are only used offline. Unlimited budget uses 140 cents per slot (maximum minimum direct cost). Existing full-matrix feedback assumption remains. Validate baseline equivalence and bounds using tests. No core changes.

Run:
    python -m pytest tests/test_riva_v3_capacity.py -q
    python -m experiments.audit_riva_v3_capacity --input datasets/reference/observations.csv --seeds 3 --episodes 10 --steps 20 --energy-budget 20 --output riva_v3_capacity_audit.json

120 episodes, 2400 slots including partition. Compare with frozen RIVA counts on matching seed/episode/settings; no claim of execution or successful tests here. Preserve output hashes, source commit and dirty status. The source report does not prove clean checkout; do not discard local work. 
