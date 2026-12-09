# RIVA V3 — theory and preliminary novelty assessment (2026-12-09)

## Evidence
User-provided riva_validation_v3.json parsed in full: 840 episodes, 16,800 slots, three seeds, ten 20-slot episodes per policy/scenario/seed, 40 normalized energy per episode. No packet accounting, slot accounting, wait accounting or energy-budget violations; 210 partition episodes all had zero delivery. Not a new simulator execution or complete pytest certification.

| Scenario | V2 useful delivery | V3 | Matched Greedy V3 |
|---|---:|---:|---:|
| Normal | .765 | .9558333 | .9541667 |
| Severe | .0483333 | .4225 | .425 |
| Extreme | .0033333 | .0933333 | .0933333 |

Normal V3/Greedy counts by seed: 384/384, 383/384, 380/377. Severe: 173/174, 163/163, 171/173. Extreme: 45/45, 33/33, 34/34. These are paired simulation seeds on one historical development evaluation segment, not independent field datasets.

Severe mean episode delay V3 34.37946 vs Greedy 51.22537 min; mean AoI 61.0364 vs 77.58629; reconstruction loss .0512107 approximately vs .0449291 (worse); energy/useful 1.37933 vs 1.38196. Extreme delay 34.8 vs 63.7 min; AoI 124.305 vs 144.175; energy/useful 2.70536 vs 3.09116; reconstruction loss .228956 vs .244812. Delays/AoI are existing episode-averaged metrics and conditional on available deliveries/receiver readings. Report missing fraction too.

Ablations: V3 without lookahead matches normal and extreme useful delivery and reconstruction, with lower extreme energy/useful (2.49152 vs 2.70536); severe delivery .424167 vs .4225 and energy/useful 1.33914 vs 1.37933. No evidence that retry lookahead improves these conditions. No-error version nearly matches delivery; small utility effects, no claim of large reconstruction-specific gain. Calibration-only gives 95.5833%, 31.6667%, 4.6667%; single-link only 77.9167%, 4.8333%, .3333%. Architecture drives most throughput improvement.

## Mathematical formulation and proof scope
State includes released queue, receiver state, buffered packet IDs, delayed observations, remaining energy b and deadlines. An ideal control objective is minimize expected cumulative bounded reconstruction loss plus energy and freshness costs under feasibility, deadlines and one action per slot. RIVA is a heuristic, not proven to optimize that objective.

Current utility for a newer packet is U=.2+.3G+.5(L_before-L_after), G in [0,1], L in [0,1], hence -.3 <= U <= 1. Stale packet U=0. For latest source measurement, L_after=0, so U>=.2. This is a deterministic source-snapshot loss proxy, not future hydrological estimation.

Buffered single-packet DP with fixed utility U>=0, independent conditional attempt outcomes given frozen marginal forecast f_t, fixed tick cost c, price lambda per tick, remaining b:
V_t(b)=max(V_{t+1}(b), f_t U+(1-f_t)V_{t+1}(b-c)-lambda*c), with attempt excluded when b<c or f_t=0, V_H=0. Track N_t=1+(1-f_t)N_{t+1}(b-c) if attempt, otherwise N_{t+1}(b), tie prefer smaller N. Backward induction proves value optimality within this simplified model: base no slots, inductively choose between wait and attempt with optimal continuation. Ignoring competition, correlation, changing utility and future observations/masks is an explicit approximation. O(HB) time and memory in integer ticks, pseudopolynomial. Queue sorting O(Q log Q), A direct scores O(A) excluding rate array calculation and calibration sorting. Not global optimality or RL convergence.

Upload index J=(p_u V-lambda*c_u)/(1+p_u N); denominator positive. It is a ratio of expectations for occupied slots only (not elapsed delay). Because N>=0, normalization preserves sign and reduces any positive unnormalized index; if certain upload/forward and one forward attempt, J=(U-lambda*(c_u+c_f))/2. The continuation DP maximizes net value, not the ratio itself. Hence no ratio-optimality claim. Under mask-enforced affordability and nonnegative costs, induction establishes nonnegative remaining energy up to numerical tolerance; by queue expiry/completion conditions no late packets are credited. Partition mask allows only wait. These are simulator invariants, not real-world safety or reliability guarantees.

Availability-conditioned SNR residual q is one-sided per channel, max across jointly available RIS entries. Finite-rank quantile has familiar marginal coverage under exchangeable calibration/test scores, assumptions not demonstrated for temporal selection and online correlated traces. Conditional SNR coverage excludes outages and is not packet delivery reliability. Observed conditional lower coverage normal 89.88%, severe 88.68%, extreme 89.17%. Full CSI feedback after slot is a simulation assumption.

## Preliminary related-work review (not exhaustive)
- Sensor data scheduling for optimal state estimation with communication energy constraint (2011), https://www.sciencedirect.com/science/article/pii/S0005109811001385 — energy-constrained error minimization established.
- Scheduling to Minimize Age of Incorrect Information with Imperfect Channel State Information (2021), https://www.mdpi.com/1099-4300/23/12/1572 — freshness/error semantic metrics with imperfect CSI established.
- Optimal Sensor and Relay Nodes Power Scheduling for Remote State Estimation with Energy Constraint (2020), https://www.mdpi.com/1424-8220/20/4/1073 — relay/sensor power scheduling and estimation error under energy constraints established.
- Optimizing Information Freshness in Two-Hop Status Update Systems under a Resource Constraint (2020 preprint), https://arxiv.org/abs/2007.02531 — two-hop constrained MDP freshness scheduling established.
- Multi-hop sensor network scheduling for optimal remote estimation (2021), https://www.sciencedirect.com/science/article/abs/pii/S0005109821000182 — multi-hop estimation/energy co-design established.
- Calibrating AI Models for Wireless Communications via Conformal Prediction (2022 preprint, later published), https://arxiv.org/abs/2212.07775 — conformal channel prediction established.
- TRACE-CRC (2026), https://proceedings.mlr.press/v329/rezaei26a.html — trajectory-aware conformal CSI calibration established.
- Value of Information in Remote Estimation Subject to Delay and Packet Dropouts, https://ieeexplore.ieee.org/abstract/document/10384193 — VoI triggering and communication cost tradeoff established.

Candidate difference: specific combination of availability-conditioned per-channel lower SNR mask, full-slot single-stream fallback and common receiver utility/expected occupied-slot index for dual direct or two-hop relay scheduling; diagnostic relaxed bounds and hydrological replay. No proof of first publication, legal novelty, inventiveness, or patentability. Do not claim a new fundamental RL algorithm. No patent search or comprehensive full-text systematic review completed in this phase.

## Fast completion
Retain full V3 and no-lookahead reference, freeze weights and compare at budgets 10,20,40 with matched 20-slot horizon. Existing budget 40 is mostly nonbinding; 10/20 provide meaningful constraint. Use the existing budget-40 results rather than rerunning. Independent USGS evaluation with frozen choices and more seeds remains required. No code changes or retraining in this phase. Finalize claims only after energy sensitivity, full regression and independent validation.
