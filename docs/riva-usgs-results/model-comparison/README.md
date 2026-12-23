# RIVA model comparison

Historical USGS observations drive a simulated radio. The study compares ten scheduling rules and variants with three trained dispatch controllers. It covers 18 communication, reliability and computation metrics. It does not estimate flood forecasting accuracy or field radio reliability.

## Main result

In 54 matched Potomac windows under severe shared outages, adaptive RIVA delivered 748 of 2,107 arrivals. It lowered mean reconstruction loss by 41.3% relative to count greedy. The paired loss difference was −0.0641 with a pointwise 95% seed bootstrap interval of [−0.0854, −0.0449]. It won on all 18 seeds in each station replay. Both stations used the same radio traces.

| Policy | Delivery | Mean loss | P95 loss | Delay in minutes | Useful updates per energy unit |
|---|---:|---:|---:|---:|---:|
| Adaptive RIVA | 35.50% | 0.09097 | 0.2837 | 32.75 | 0.738 |
| Static minimax | 35.45% | 0.09097 | 0.2837 | 32.75 | 0.737 |
| Independence | 35.26% | 0.09101 | 0.2837 | 32.77 | 0.733 |
| Count greedy | 32.13% | 0.15505 | 0.4813 | 34.83 | 0.651 |
| Q-learning | 31.85% | 0.10208 | 0.3147 | 33.40 | 0.692 |
| DQN | 34.03% | 0.09223 | 0.2837 | 33.51 | 0.714 |
| Double DQN | 33.51% | 0.10562 | 0.3311 | 34.55 | 0.694 |

Adaptive tied static minimax and the empirical plug-in on reconstruction loss across the 18 Potomac seeds. Its sign test against DQN was inconclusive after Holm correction (p = 0.830). DQN had the lowest loss at every budget in a separate, smaller sweep. Training seed also changed which learned model delivered the most packets. The evidence supports specific comparisons, with no universal winner.

## Design

| Experiment | Data and conditions | Policies | Episodes |
|---|---|---:|---:|
| Main | Two stations, severe shared outages, 18 seeds, 3 windows per seed | 13 | 1,404 |
| Outage | Potomac, 5 independent failure probabilities, 8 seeds, 2 windows | 13 | 1,040 |
| Budget | Potomac, 5 energy caps, 8 seeds, 2 windows | 6 | 480 |
| Sensor count | Synthetic, 6 source counts, 8 seeds, 2 windows | 6 | 576 |
| Fit sensitivity | Potomac, 2 more fits, same main windows | 3 | 324 |

These are 3,824 **policy episodes**, including repeats across policies and fits. Of these, 1,080 reproduce a subset of the original USGS archive. Those episodes matched their historical starts, cumulative radio trace hashes, arrivals, targets, missing readings, useful counts, energy and loss. The two datasets are USGS 08176500 (chronological last 20% of available times in 2025) and USGS 01638500 (1–15 January 2026). The simulation assumes each observation becomes available 15 minutes later. The earlier reference period supplies reference test scales. The full reference station supplies external test scales by variable and unit.

Each five-hour window contains 20 slots of 15 minutes. The queue holds 128 packets. Three radio nodes support at most two direct payloads per slot or a single relay hop. All policies have the same deadlines, energy costs and underlying radio realizations within each comparison. The receiver, queue, channel and budget reset each window. Online estimators may carry history across windows within a seed. The first direct state comes from the stationary distribution with a one-slot report lag. The first relay report is current.

Main settings use failure probability 0.25 per up node per slot, recovery 0.20, rain setting 30 mm and a common survival draw with mixture weight 0.85. Remaining survival draws and recoveries are independent. The main budget is 20 modeled energy units. The outage sweep keeps recovery and rain fixed, uses independent transitions and varies failure probability from 0 to 0.60. The sensor sweep creates nested independent synthetic source series with a reading per slot. The service capacity stays fixed. Its results describe offered load, with no claim about scaling the physical radio network.

The six-policy sweeps use adaptive RIVA, independence, count greedy, Q-learning, DQN and Double DQN. Main seeds 701–718 and sweep seeds 801–808 are separate. The simulator seed adds 10,000 to each. Shared radio traces prevent treating stations as independent replications. Historical windows may overlap. This extension is exploratory.

## Metrics and tables

The [main table](data/main.csv) and [seed table](data/by_seed.csv) contain both station replays. Ratios pool numerator and denominator across the indicated windows. A blank means a metric is undefined or inapplicable.

| Group | Measure | Definition |
|---|---|---|
| Communication | Packet delivery ratio | Packets completed at the destination divided by arrivals, including pending arrivals in the denominator |
| Communication | Throughput | Delivered packets per five-hour window divided by five. Packet sizes are unspecified |
| Communication | End-to-end delay | Mean minutes from observation timestamp to delivery, for delivered packets |
| Communication | Age of Information | Mean post-slot age in minutes across known receiver series and slots. See missing fraction for excluded values |
| Communication | Energy efficiency | Newer receiver updates per unit of modeled communication energy. Total packets per unit also included |
| Communication | Packet drop rate | Queue overflow losses divided by arrivals. Expiry and unresolved packets are separate |
| Reliability | Reconstruction loss | Post-slot persistence error against latest released value, divided by development P90–P10 and capped at 1. Missing values cost 1 |
| Reliability | Outage resilience | PDR at failure probability 0.60 divided by PDR at 0 in the [independent sweep](data/resilience.csv) |
| Reliability | First reception delay | Mean time to any first delivery from window start in successful windows. Windows without reception are right-censored at 300 minutes and reported separately |
| Reliability | Deadline violation rate | Misses among arrivals whose release plus 120 minutes falls within the observation horizon. Success at the deadline counts |
| Reliability | 95th percentile loss | Linear sample quantile of the window-level mean loss, including missingness |
| Reliability | Zero-delivery probability | Fraction of windows with no destination packet |
| Computation | Inference latency | Median and P95 policy selection time, with and without feasibility checks, in microseconds |
| Computation | Training time | Wall and CPU seconds for 64 training episodes including updates and simulator interaction. Setup and validation excluded |
| Computation | Memory consumption | Highest sampled process RSS in MiB after a slot. Includes interpreter, data and environment |
| Computation | Algorithm complexity | Analytical worst-case per-decision order for action selection and mask. Excludes queue preparation and simulation |
| Computation | Convergence speed | First of two consecutive checkpoints with at least 30% validation PDR. This descriptive threshold can be met before training |
| Computation | CPU utilization | Process CPU time divided by elapsed time during feasibility and decisions, as percent of one core |

For adaptive RIVA in the main Potomac comparison, 830 of 1,366 mature arrivals missed deadlines. There were no overflow drops, 830 expiries and 529 packets still pending. A low reconstruction error can coexist with a high deadline violation rate.

## Interpretation of the policies

Adaptive estimates joint survival from delayed reports and uses a two-endpoint regret calculation. Static retains the full feasible interval. Independence multiplies marginal probabilities. The plug-in estimates one survival value and the lower rule selects the lowest feasible survival probability. Age-only changes valuation and ranking together. Original RIVA uses empirical mode feedback. Count greedy ranks by expected packet count per cost. Cold and frozen RIVA also see post-slot simulated signal feedback. They respectively allow or block uncalibrated links while learning the link margin. These are variants of shared simulation code.

Each trained controller chooses among wait, best single-link transmission, best two-link transmission, upload and forward. A shared heuristic selects a feasible representative for each direct class using observed eligible utility per cost and rate margin. All three share receiver-aware queue ranking. They are restricted-action baselines for dispatch. The learned inputs exclude future observations and hidden radio truth. They include queue length, available options, time, energy, receiver coverage, packet utility, reported link availability and scenario parameters. The learners receive simulator rewards during training only.

Each method gets three training seeds (101, 102, 103), 64 episodes per fit and no search over hyperparameters. The earlier 80% of the reference development partition is used for training. Four fixed windows from its remaining 20% are used for validation every eight episodes including initialization. All training uses severe shared outages at budget 20. Fit 101 at episode 64 is the main evaluation model. All three fits use the same external test windows for [sensitivity analysis](data/sensitivity.csv). The reference test windows and external station were excluded from learning.

Training reward per slot equals half the number of useful deliveries minus the slot's mean reconstruction loss and 0.025 times energy spent. Discount is 0.90 and exploration falls linearly from 0.90 to 0.05. Tabular Q-learning uses discretized features, step size 0.18 and 1,280 updates. DQN and Double DQN use 16 inputs, 32 ReLU units, five outputs, replay batches of 32, a target copy every 80 updates, Huber loss and Adam at 0.002. Each fit has 1,249 gradient updates. Double DQN selects its next action with the online network and evaluates it with the target network. The [validation checkpoints](data/checkpoints.csv) and [per-fit times](data/training_time.csv) expose variation. A threshold crossing alone gives no evidence of asymptotic convergence.

The [compute table](data/compute.csv) uses a fresh process per policy, one warm-up window and nine timed windows on Potomac seeds 701–703. All 117 timed window delivery counts agreed with main runs. Linux AMD EPYC 7763 host with single-threaded BLAS. Timings depend on host load, especially concurrent training. A = 264 direct actions, C = 3 channels, W ≤ 256 residuals per channel, H = 32 hidden units, F = 16 input features, K = 5 options. Fixed-size survival grids are constants. Learning controllers pay for action sorting before look-up or inference.

## Statistical analysis

[Potomac tests](data/pairs_potomac.csv) and [reference tests](data/pairs_reference.csv) compare each pair's loss pooled within seed. Wins favor the left policy. Ties within 1e−12 are excluded. Exact two-sided binomial sign tests receive Holm correction across 78 unordered policy pairs separately in each station. An adjusted p-value describes evidence about directions across seeds, conditional on the selected fits. It does not rank expected effect sizes. For mean differences and efficiency, resample the 18 paired seed clusters 10,000 times with replacement and recompute pooled ratios. Intervals use the 2.5th and 97.5th percentiles without a multiplicity adjustment. [Sweep intervals](data/sweep_intervals.csv) use the corresponding eight clusters. Treat small-sample percentiles and sweeps as descriptive. Reported intervals exclude variation from refitting learned models.

## Rebuild the figures

Run the following in this directory with Python 3.12, NumPy 2.3.5, pandas 2.2.3 and Matplotlib 3.10.8. The check recomputes selected main metrics, both sets of sign tests, retention and Pareto membership from the supplied tables. The plotting script writes PNG and vector PDF versions.

```bash
python check_tables.py
python figures.py
```

## Figures

![Policy performance](figures/01_performance.png)

![Packet delivery under outages](figures/02_outage.png)

![Loss and energy budgets](figures/03_budget.png)

![Validation over training](figures/04_learning.png)

![Host and replay latency](figures/05_latency.png)

![Sensor load](figures/06_sensors.png)

![Pareto frontier](figures/07_pareto.png)

![Corrected comparisons](figures/08_significance.png)

![Ablations](figures/09_ablation.png)

![Energy efficiency](figures/10_efficiency.png)
