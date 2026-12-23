# RIVA results from two USGS stations

> [Model comparison](model-comparison/) covers 13 policies, 18 metrics and 10 figures, including DQN, Double DQN and Q-learning.

> [Reviewer analysis](reviewer/) includes tail loss, zero-update windows, paired seed tests, penalty sensitivity and reproducible scripts.

Historical discharge and gauge-height measurements were replayed over simulated radio links. Both stations used the same radio draws. These experiments measure delivery and reconstruction, with no field test of warning accuracy.

## Useful updates under extreme shared outages

| Station | Independence | Adaptive | Relative change | Paired 95% interval |
|---|---:|---:|---:|---:|
| Reference 08176500 | 473 | 524 | +10.8% | +6.6% to +14.8% |
| Potomac 01638500 | 473 | 521 | +10.1% | +6.1% to +14.1% |

A useful update advances the receiver timestamp. The loss intervals for this comparison include zero. Under extreme independent outages the independence rule delivered 492 updates versus 478 for adaptive at each station and had lower mean loss.

## All ten policies under extreme shared outages

Loss is the mean of per-seed loss ratios. Updates are totals over 144 five-hour windows. Energy is modeled action cost per window and excludes standby and signaling.

| Policy | Reference loss | Updates | Energy | Potomac loss | Updates | Energy |
|---|---:|---:|---:|---:|---:|---:|
| Adaptive | 0.46923 | 524 | 9.988 | 0.47716 | 521 | 9.987 |
| Independence | 0.47601 | 473 | 9.975 | 0.48417 | 473 | 9.974 |
| Static minimax | 0.46820 | 522 | 9.987 | 0.47475 | 522 | 9.986 |
| Empirical | 0.47703 | 526 | 9.989 | 0.48495 | 527 | 9.988 |
| Low joint survival | 0.47601 | 473 | 9.975 | 0.48417 | 473 | 9.974 |
| Age only | 0.46954 | 500 | 9.809 | 0.48356 | 497 | 9.765 |
| Raw RIVA | 0.47376 | 544 | 10.064 | 0.48149 | 542 | 10.064 |
| Count greedy | 0.55600 | 544 | 12.464 | 0.55896 | 544 | 12.490 |
| Cold RIVA | 0.47098 | 547 | 10.056 | 0.47871 | 545 | 10.056 |
| Frozen RIVA | 0.85199 | 115 | 2.923 | 0.85511 | 115 | 2.931 |

Compared with count greedy, adaptive used about 20% less modeled energy and delivered fewer updates. Cold RIVA used additional channel feedback. Static minimax had the lowest mean loss in this setting.

## First reception under extreme shared outages

| Station | Both readings by 1 hour | Both by 5 hours | No reading by 5 hours | Lower bound as share of mean adaptive loss |
|---|---:|---:|---:|---:|
| Reference | 27/144 | 102/144 | 16/144 | 92.9% |
| Potomac | 27/144 | 101/144 | 16/144 | 91.0% |

The receiver starts empty. Missing readings incur one unit of loss until first reception. The lower bound relaxes rate, energy and deadline constraints.

## Data tables

- [All policies and conditions](tables/policies.csv)
- [Paired contrasts and confidence intervals](tables/paired.csv)
- [First reception by slot](tables/timing.csv)
- [Synthetic startup experiment](tables/factorial.csv)

The historical experiment covers 14,400 policy episodes across two stations, five conditions and ten policies. Each cell uses 24 seeds with six windows per seed. Timing diagnostics reuse a subset of these episodes. Intervals use 10,000 paired seed bootstrap draws without adjustment for multiple comparisons. Windows can overlap. In the tables, product denotes the independence rule, greedy denotes count greedy, and suffixes i and c denote independent and shared outages. Relative effects are percentages. Bound shares are fractions.

## 1. Paired effects

Differences between the adaptive rule and the independence rule in five simulated radio conditions. Positive update differences and negative loss differences favor adaptive. Intervals are paired 95% bootstrap estimates.

![Paired effects](figures/01_paired_effects.svg)

## 2. Greedy tradeoff

Adaptive compared with count-greedy scheduling under extreme shared outages. The modeled energy reduction came with fewer useful updates. Updates per unit of energy are totals divided by total simulated action cost.

![Greedy tradeoff](figures/02_greedy_tradeoff.svg)

## 3. Loss components

Components of adaptive loss under extreme shared outages. Dark bars show the six-state lower bound as part of total mean loss. The orange component also includes constraints omitted by the relaxation.

![Loss components](figures/03_loss_components.svg)

## 4. Startup conditions

Synthetic cold RIVA study. Two initial node distributions were crossed with two first-report ages. Bars show mean loss with descriptive 95% intervals. The 4.86-fold difference uses the current-report pair under extreme independent outages.

![Startup conditions](figures/04_startup_conditions.svg)

## 5. First reading

Under extreme shared outages, adaptive first received both gauge height and discharge within one hour in 27 of 144 windows per station. The dashed curve shows when two first deliveries were possible in a relaxation that ignores decoding, deadlines and energy. Each point is cumulative.

![First reading](figures/05_first_reading.svg)

## 6. Update totals

Useful updates during 144 five-hour windows per policy and station under extreme shared outages. Cold RIVA had additional simulated signal feedback and the highest update count.

![Update totals](figures/06_update_totals.svg)

## 7. Potomac window

One Potomac window under simulated extreme shared outages. It starts on 11 January 2026 at 18:00 UTC. The window had the largest gauge-height range in the sampled Potomac source data, independent of policy performance. There are no receiver values in the first two slots. Overlapping lines indicate matching values. This illustration cannot establish average performance.

![Potomac window](figures/07_potomac_window.svg)
