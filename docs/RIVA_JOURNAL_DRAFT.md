# Receiver-information-aware slot-normalized scheduling for energy-constrained wireless monitoring under delayed channel observations

**Working journal manuscript — research draft, not submission-ready.** Authors, affiliations, target journal, final experiments and citation formatting remain to be supplied. FLOOD-RISE frontend is out of scope.

## Abstract

Energy-constrained monitoring networks must maintain useful receiver information despite delayed channel observations and unavailable links. We study a causal scheduling heuristic, Receiver Information Value with Anticipatory Relay Allocation (RIVA), that ranks numerical measurements by freshness and bounded reconstruction benefit, and compares direct and store-and-forward relay actions on an expected occupied-slot basis. The system includes a synthetic RIS-assisted scalar radio model, OMA/NOMA/RSMA candidates, single-link fallback, hard incremental-energy budgets and availability-conditioned empirical SNR margins. We identify a calibration-startup failure mode and evaluate a provisional zero-margin treatment using matched policies. In a geographically independent Potomac replay with five simulator seeds, the treatment increases extreme-condition useful delivery from 215/1971 to 292/1971 and reduces missing-penalized reconstruction loss from 0.253018 to 0.028464. Under the same startup treatment, RIVA reduces severe reconstruction loss relative to Radio Greedy from 0.015000 to 0.009581; an AoI-based adaptation remains competitive and pre-calibration provides a stronger reconstruction reference. These results establish a simulation-specific trade-off, not universal scheduling superiority, physical radio performance or operational flood-warning readiness. The final isolated normalization comparison is pending.

## I. Introduction

A high packet-delivery rate alone does not characterize the information available at a remote monitoring receiver. Older packets can have less value than recent observations, and missing measurements can render receiver reconstruction undefined. Direct and relayed transmission also occupy different numbers of slots. Under a hard energy budget and imperfect observations, a practical scheduler must decide whether to spend resources on a direct update, a relay upload, a buffered forward or waiting.

The candidate contribution is a specific common occupied-slot decision heuristic combining receiver measurement utility and causal radio feasibility. The mathematical relay threshold, a relaxed capacity diagnosis and matched startup experiments support the contribution. We do not claim to originate VoI, AoI, RIS, cooperative relaying, conformal prediction or uncertainty-calibration initialization. The provisional startup correction is an experimental control and an engineering fix, not independently established algorithmic novelty.

## II. Related work and novelty boundaries

Wang and Hirche (2023) study information-value triggering for remote estimation under delay and packet loss [1]. Gu et al. [2] optimize freshness with a resource-constrained two-hop relay. Zakeri et al. [3] study stochastic multi-source full-duplex relaying via CMDP, drift-plus-penalty and learning. The relay-assisted status-updating model [4] studies direct delivery and relaying of a simultaneously transmitted update using stationary age distributions. Finite-horizon sensor/relay energy scheduling [5] and energy-harvesting two-hop remote estimation [6] address related energy-error trade-offs. Wireless conformal calibration [7] predates our model; scarce-sample infinite intervals are a known statistical issue [8]. Our specific formulation compares direct adaptive modes and separate relay upload/forward decisions using a bounded numerical reconstruction utility and an occupied-slot denominator. These distinctions are based on the accessed system-model sections of [3,4] and indexed records/abstracts for other sources; some full texts were blocked. No exhaustive absence or patentability claim.

## III. System model

Historical USGS measurements (two series) are released to a causal queue at an assumed availability timestamp. Each 15-minute simulation slot supports at most one radio action; direct actions can carry at most two logical payloads. Deadlines are 120 minutes after assumed availability. Each episode resets the receiver, queue, relay and energy budget; per-channel calibration samples persist across episodes of a seed. The full V3 action set has 264 direct configurations plus wait/upload/forward. Each direct action chooses access mode, channel, RIS configuration and split; endpoints of OMA support a single available link. Rates are ideal spectral efficiencies; threshold 0.5. The radio model is synthetic and not inferred from the measured water data. Relay hops are simulated with known Markov parameters and delayed observations. OMA/NOMA/RSMA use identical nominal bandwidth and total average power; normalized action costs distinguish modes and RIS changes. Wait has zero incremental communication cost, omitting standby power. No joule or battery-life claim.

The latest source-available value x_k(t) is the evaluation target, not an unknown future state. The receiver maintains the latest delivered measurement hat{x}_k(t). For development-only positive scale S_k, L(x,z)=min(1,abs(x-z)/S_k) for known z, and L=1 for missing z. Scales for unseen station series are obtained by variable/unit from development. The historical replay cannot establish prediction accuracy for future floods.

## IV. Method

For a packet newer than the receiver's current value, use U=0.2+0.3G+0.5 DeltaL, where G is timestamp improvement capped at one using a 300-minute freshness scale (one when missing), and DeltaL is the decrease in bounded loss against the current source-available target. Stale or absent packets have zero utility. Rank by utility, then earliest deadline and packet identity. Pick two distinct series for direct candidates; relay upload requires an unbuffered packet and sufficient time; forward requires buffered payload.

Per-channel calibration stores up to 256 previous slot residuals, each the maximum nonnegative SNR overestimate across jointly observed/actually available RIS entries. Use rank ceil(0.9(n+1)); if rank exceeds n, the radius is infinite. In the startup treatment use zero provisional margin for unbounded channels only, preserving observed availability and finite margins. This provisional treatment has no coverage guarantee. The full post-slot simulated CSI matrix is assumed available for calibration; delayed observations alone are used for action selection. Conditional calibration excludes outages and does not imply joint end-to-end success. Temporal dependence limits conformal interpretation.

For direct action a, J_D(a)=sum_i I_i(a) p_hat(mode,i) U_i - lambda c_a, with I_i the conservative-rate eligibility and p_hat a Beta(1,1)-smoothed frequency of selected stream outcomes. For forwarding, J_F=p_f U-lambda c_f. The wait score is zero. For one possible future forward, V=max(0,p_f U-lambda c_f), N=1 if positive beyond tolerance and 0 otherwise. An upload has J_U=(p_u V-lambda c_u)/(1+p_u N). Only feasible actions under the remaining budget, deadline and observed mask compete. Choose largest positive score, preferring lower cost on a tie. lambda=0.025.

**Restricted proposition.** For fixed nonnegative costs, positive packet utility, p_u,p_f in [0,1], sufficient budget and at least two slots, a positive upload index exists exactly when p_u p_f U > lambda(c_u+p_u c_f), ignoring numerical tie tolerance. Proof: if forward value is nonpositive, V=0, so upload net is nonpositive. Otherwise N=1 and multiplying the inequality J_U>0 by the positive denominator gives the claimed threshold. Conversely the threshold implies positive forward value and positive upload net. This is a comparison with wait, not global optimality; a direct or forward action with larger score can still win. In the implementation forward cost is represented in 0.05-energy ticks; the configured 1.35 cost is exactly 27 ticks. A finite-horizon extension uses a single-packet DP maximizing net value and tracks expected attempts. The value-optimal DP followed by normalization is not generally ratio-optimal. Ranking is O(Q log Q), direct scoring O(A) for fixed stream count, one-slot continuation O(1); full DP O(HB) with integer budget B, excluding radio/calibration computation.

**Startup observation.** ceil(0.9(n+1))<=n iff n>=9. Thus a channel can have observed feasible direct rates yet its calibration mask blocks every dependent action until nine eligible residuals have accumulated. Outages reduce eligible samples, extending the startup period. This explains the initialization bottleneck under this implementation, not a new theorem about conformal prediction in general.

## V. Evaluation protocol and existing results

Primary outcome: pooled missing-penalized reconstruction loss, with known-only loss and missing fraction reported separately. Secondary: useful packet ratio, total normalized energy, energy/useful, defined-episode mean delay and AoI, undefined counts and no-delivery episodes. Use paired simulator seeds, not slots as independent replicates. Development and geographic external data do not establish independent RF environments. The separate pre-calibrated reference receives additional development feedback with uncharged collection cost. Prior RIVA contextual and selected-report variants are retained as negative exploratory results, not promoted.

The following table reproduces the supplied Potomac startup report (50 episodes per group, 1971 arrivals and 1986 reconstruction targets; seeds 8–12; budget 20). Values verified from stored JSON; not a simulator rerun.

| Scenario | Policy | Useful count | Loss | Energy/useful | Missing |
|---|---|---:|---:|---:|---:|
| Normal | Frozen |1427|.013989036|.680434|21|
| Normal | Cold RIVA |1492|.003066303|.650087|0|
| Normal | Cold Greedy |1500|.003408840|.644667|0|
| Normal | Cold AoI |1492|.003066303|.650087|0|
| Normal | Warm RIVA |1501|.002863030|.645849|0|
| Severe | Frozen |624|.060226845|1.494535|102|
| Severe | Cold RIVA |680|.009580726|1.400206|2|
| Severe | Cold Greedy |670|.015000069|1.420672|2|
| Severe | Cold AoI |688|.009840397|1.375785|2|
| Severe | Warm RIVA |690|.008701124|1.383638|0|
| Extreme | Frozen |215|.253017797|2.299395|476|
| Extreme | Cold RIVA |292|.028463923|2.229110|21|
| Extreme | Cold Greedy |293|.035631853|2.495358|27|
| Extreme | Cold AoI |292|.026552491|2.220514|21|
| Extreme | Warm RIVA |292|.020202415|2.235753|6|

Cold RIVA beats frozen useful delivery in all five Potomac seeds per scenario. The severe loss is lower than matched Greedy in all five seeds, and extreme loss is lower in all five. AoI matches normal and extreme counts per seed and beats severe delivery in all five; severe loss differences are mixed. Compared with frozen under extreme conditions, cold RIVA improves delivery 35.81% relative, lowers pooled reconstruction loss 88.75%, and spends 31.66% more total energy. Most loss reduction reflects missingness, not numerical accuracy for known readings.

Capacity diagnosis on frozen development trajectories: in extreme scenario 1200 arrivals, optimistic unlimited-energy true-channel bound 353, observed bound 211, calibrated bound 140 and actual delivery 112. These are recorded-trace relaxed bounds ignoring packet identities, arrival timing, deadlines and switching costs, not an achievable optimum or causal attribution. No scheduler can deliver through a genuine complete partition. The study uses synthetic radio and assumed CSI costs.

**Final comparison:** insert actual results from benchmark_riva_final.py after execution. Candidate cold RIVA versus unnormalized index (same utility/masks), matched Greedy, AoI adaptation, QR-DQN with fixed development training budget, and OMA-only ablation. Report all outcomes; if occupied-slot normalization does not improve the trade-off, revise the contribution toward the empirical capacity/startup diagnosis or seek mentor review rather than asserting algorithmic gains.

## VI. Limitations and discussion

No field radio data, measured joules, physical RIS validation, pilot overhead or packet-error calibration; ideal two-stream rate model and full post-slot CSI. Known Markov parameters are simulator assumptions. External receiver interval evaluations are zero at unseen station; no coverage claim there. Repeated episodes share overlapping historical windows; five seeds cannot substitute for independent sites. The Potomac dataset metadata indicates approved-only ingestion and matching hashes, but raw CSV and database were not supplied for independent verification. Reports record a dirty working tree, so clean reproduction remains necessary. No claim of global optimality, stable queue under arbitrary loads, universal superiority, flood-event forecasting or emergency deployment. The limited QR-DQN baseline does not establish convergence or state-of-the-art RL performance. Exact reproduction of published baselines would require matching their original models; our comparisons are common-platform adaptations. No claim that adaptive NOMA/RSMA helps until mode ablation is executed.

## VII. Conclusion

RIVA provides a specific low-complexity scheduling formulation and a reproducible candidate framework to study receiver reconstruction under degraded simulated channels. The completed experiments expose a reproducible calibration-startup bottleneck and show a meaningful trade-off against matched Greedy on independent hydrological replay. Competitive AoI and warm calibration results limit the claim. The isolated slot-index comparison and clean reproduction are prerequisites to stronger novelty statements.

## References (working bibliography; verify full publication metadata before submission)

[1] Wang and Hirche, Value of Information in Remote Estimation Subject to Delay and Packet Dropouts, 2023. https://doi.org/10.1109/CDC49753.2023.10384193
[2] Gu et al., Optimizing Information Freshness in Two-Hop Status Update Systems under a Resource Constraint. https://arxiv.org/abs/2007.02531
[3] Zakeri et al., Minimizing the AoI in Resource-Constrained Multi-Source Relaying Systems: Dynamic and Learning-based Scheduling. https://arxiv.org/abs/2203.05656
[4] Age of Information in Relay-Assisted Status Updating Systems. https://arxiv.org/abs/2107.01833
[5] Optimal Sensor and Relay Nodes Power Scheduling for Remote State Estimation with Energy Constraint. https://doi.org/10.3390/s20041073
[6] Optimal transmission scheduling for remote state estimation in CPSs with energy harvesting two-hop relay networks. https://www.sciencedirect.com/science/article/pii/S0005109823001152
[7] Calibrating AI Models for Wireless Communications via Conformal Prediction. https://arxiv.org/abs/2212.07775
[8] Extreme conformal prediction: Reliable intervals for high-impact events. https://doi.org/10.1007/s10687-026-00536-9

Data sources: USGS 08176500, 08168500 and 01638500. Include exact downloadable dataset records, dates, parameter codes, quality policies, and code/data availability statement after preserving provenance.
