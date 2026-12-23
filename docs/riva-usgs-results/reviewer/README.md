# RIVA robustness and baseline comparisons

[Main results](../) · [All metrics](performance.csv) · [Paired tests](seed_comparisons.csv) · [Sensitivity](penalties.csv)

This post hoc analysis reuses 14,400 policy episodes. It adds diagnostics to the two-station USGS replay with simulated radio conditions. No new stations or field trials were added.

## Where adaptive scheduling helped

Each row compares adaptive with count greedy. Lower reconstruction loss is better. Each policy faces the same 144 windows in each setting.

| Shared outages | Station | Mean loss, adaptive / greedy | 90th percentile, adaptive / greedy | Useful updates, adaptive / greedy |
|---|---|---:|---:|---:|
| Severe | Reference | 0.0844 / 0.1280 | 0.2022 / 0.3258 | 2,148 / 1,944 |
| Severe | Potomac | 0.0912 / 0.1387 | 0.2110 / 0.3260 | 2,113 / 1,909 |
| Extreme | Reference | 0.4692 / 0.5560 | 1.0000 / 1.0000 | 524 / 544 |
| Extreme | Potomac | 0.4772 / 0.5590 | 1.0000 / 0.9925 | 521 / 544 |

With severe shared outages, adaptive reduced mean loss by about 34% and delivered more updates at both stations. With extreme shared outages, it retained an average loss advantage and used about 20% less modeled energy, but delivered fewer updates. Static minimax had slightly lower average loss than adaptive under extreme shared outages. No single rule dominated every comparison.

![Mean loss across all 100 settings](mean_loss.png)

## Reliability in difficult windows

The worst 15 of 144 windows had mean loss 1 for adaptive under extreme shared outages at each station. Its average advantage over count greedy did not carry over to the 90th percentile. Loss 1 is the maximum under the original unit penalty.

![90th percentile loss](tail_loss.png)

Adaptive and the independence rule each had 16 windows without a useful update at each station under extreme shared outages. Adaptive reached the offline lower bound on missing readings in 119 reference windows and 118 Potomac windows, versus 72 at each station for count greedy. Reaching the bound can include windows with no feasible service.

![Windows with no useful updates](no_update.png)

## Consistency across seeds

Extreme shared outages. Wins, ties and losses favor adaptive when loss or energy falls, or when updates increase. Differences are adaptive minus comparator. Energy uses modeled units per episode. Updates are per episode.

| Comparator | Metric | Reference W/T/L | Holm p | Potomac W/T/L | Holm p |
|---|---|---:|---:|---:|---:|
| Count greedy | Loss | 23/1/0 | 0.000054 | 22/0/2 | 0.00743 |
| Count greedy | Energy | 24/0/0 | 0.000032 | 24/0/0 | 0.000032 |
| Independence | Updates | 16/7/1 | 0.0522 | 16/6/2 | 0.2323 |

The update gains over independence are descriptive. Neither adjusted sign test cleared 0.05. A sign test examines the direction among non-tied seeds. The separate bootstrap intervals measure the mean paired difference and are unadjusted.

## Sensitivity to scoring missing readings

Under extreme shared outages, adaptive had lower mean loss than count greedy at both stations for every positive penalty tested (0.1, 0.25, 0.5, 1 and 2). At penalty zero, the comparison reversed. Zero gives missing targets no cost and still includes them in the denominator. This differs from mean error conditional on reception. The policies were held fixed during rescoring.

## Additional diagnostics

[Download 100 policy comparisons](diagnostics.csv) or run [diagnostics.py](diagnostics.py) with the same dependencies as below. It reads the included numeric episodes, checks the published summaries and regenerates this table and the four charts below.

### Mean loss ranks

Adaptive ranked second at both sites under extreme shared outages. Static minimax ranked first. A rank difference alone does not establish a statistically meaningful gap. Ranks count policies with lower loss plus one, treating differences within 1e-10 as ties. In the CSV, pareto_loss_energy is 1 when no other policy in that setting has both equal or lower mean loss and energy with at least one strict improvement.

![Loss rankings by station and channel](ranks.png)

### High-loss windows

Under extreme shared outages, the adaptive rule recorded no useful update in 16 of 144 windows at each station. The 90th percentile reached 1.0 for every policy except count greedy at Potomac (0.9925). The mean advantage over greedy therefore did not extend to the worst windows.

![Median and 90th percentile loss](tail.png)

### Transmission choices

Adaptive waited an average of 12.06 of 20 slots at both stations under extreme shared outages. Wait counts include slots without an eligible transmission. Each relay hop counts as one attempt. Updates per attempt can exceed one because dual actions can deliver two readings.

![Mean action counts per window](actions.png)

### Scoring sensitivity

Positive differences favor adaptive. The chart holds transmission choices fixed and varies the missing-reading penalty from zero to one. Several curves overlap near zero. The separate sensitivity table above also covers a penalty of two.

![Loss difference as missingness cost changes](sensitivity.png)

## Reproduce

From this directory with Python 3.12, run

```sh
python -m pip install numpy==2.3.5 matplotlib==3.10.8
python analyze.py
```

The script reads two compressed numeric episode tables and checks results against the parent directory's published policy table. It regenerates three CSVs and three figures. The optional extract.py accepts the original USGS research package root as its sole argument to regenerate the two inputs. The inputs omit raw observations, timestamps and station metadata beyond site labels.

- Each site has 24 seeds (701–724), six 20-slot windows per seed, five conditions and ten policies. The two sites share radio draws. Source windows may overlap. Inference is conditional on these records and the simulator.
- Mean loss averages seed ratios of summed known error plus weighted missing count to targets. Tail metrics use individual window ratios and linear quantiles. Energy per update divides total modeled cost by total useful updates. Idle slots include all waits. Dual and relay percentages condition on direct attempts and all attempts respectively.
- Two-sided exact binomial sign tests exclude absolute differences up to 1e-12. Holm correction covers all 270 tests across both sites, five settings, nine comparators and three outcomes. Percentile intervals resample the 24 paired seed clusters 10,000 times with generator seed 22126. These exploratory checks do not establish performance on unseen radio networks.
- In CSVs, product assumes independence, greedy uses count greedy, and static uses static minimax. Suffix i denotes independent outages and c denotes common shocks. Station IDs are 08176500 (reference) and 01638500 (Potomac).
