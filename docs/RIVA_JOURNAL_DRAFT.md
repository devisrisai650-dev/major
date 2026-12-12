# Receiver reconstruction under delayed channel observations: a matched simulation study of energy-constrained direct and relay scheduling

**Working journal manuscript — research draft, not submission-ready.** Authors, affiliations, declarations, final citation formatting and coauthor review remain to be supplied. Provisional target: Wireless Networks (Springer Nature). Final matched benchmark and same-machine reproducibility report received. FLOOD-RISE frontend is out of scope.

## Abstract

Energy-constrained monitoring networks must maintain useful receiver information despite delayed channel observations and intermittent link availability. This study evaluates Receiver Information Value with Anticipatory Relay Allocation (RIVA), a causal heuristic that combines bounded reconstruction utility, freshness and energy costs when selecting direct or cooperative transmissions. We characterize a startup failure mode in which an infinite empirical channel-calibration margin suppresses otherwise observable transmission opportunities. On an independent Potomac River hydrological replay, a provisional zero-margin startup treatment increased useful delivery from 215 to 292 of 1,971 arrivals under extreme simulated conditions and reduced missing-penalized reconstruction loss from 0.253018 to 0.028464, while increasing total energy consumption by 31.66%. A matched 20-seed experiment comprising 3,600 evaluation episodes showed 65.52% and 28.94% lower reconstruction loss than the common-platform greedy scheduler under severe and extreme conditions, respectively. Age-based scheduling remained competitive, and occupied-slot normalization produced no observed advantage under either degraded condition. A same-machine clean-checkout repeat reported zero discrepancies across episode, aggregate and paired statistical records within declared numerical tolerances. The findings characterize calibration-induced communication starvation and reconstruction–energy trade-offs using historical hydrological measurements and synthetic wireless channels; they do not establish physical radio performance or universal scheduling superiority.

**Keywords:** Receiver reconstruction; wireless sensor networks; delayed channel observations; relay scheduling; energy constraints; calibration startup.

## I. Introduction

A high packet-delivery rate alone does not characterize the information available at a remote monitoring receiver. Older packets can have less value than recent observations, and missing measurements can render receiver reconstruction undefined. Direct and relayed transmission also occupy different numbers of slots. Under a hard energy budget and imperfect observations, a practical scheduler must decide whether to spend resources on a direct update, a relay upload, a buffered forward or waiting.

The proposed heuristic combines receiver measurement utility and causal radio feasibility in a common occupied-slot index. The principal empirically supported contribution is the matched diagnosis of calibration-startup starvation and reconstruction/energy trade-offs under constrained simulated communication. The final ablation does not demonstrate a material standalone normalization advantage under degraded conditions. The mathematical relay threshold, a relaxed capacity diagnosis and matched startup experiments support the contribution. We do not claim to originate VoI, AoI, RIS, cooperative relaying, conformal prediction or uncertainty-calibration initialization. The provisional startup correction is an experimental control and an engineering fix, not independently established algorithmic novelty.

### Research questions and contributions

RQ1: How does the implementation's conservative feasibility mask affect useful receiver updates when channel-calibration samples are scarce? RQ2: How do matched scheduling policies trade receiver reconstruction against delivery, delay and incremental energy under simulated outages? RQ3: Does occupied-slot normalization or an expanded access-mode set add measurable benefit beyond the matched candidate?

The contribution is (i) a specified and implemented receiver-aware scheduling heuristic with a restricted relay activation condition; (ii) a controlled empirical analysis of initialization-induced feasibility loss and relaxed communication-capacity gaps, including independent geographic hydrological replay; and (iii) matched multi-seed comparisons and reproducibility evidence that expose both improvements and negative ablations. Novelty is limited to the specific formulation and empirical analysis; neither first-ever priority nor a new general calibration guarantee is asserted. See RIVA_LITERATURE_COMPARISON.md for the targeted search record and claim-to-evidence matrix.

## II. Related work and novelty boundaries

Wang and Hirche (2023) study information-value triggering for remote estimation under delay and packet loss [1]. Gu et al. [2] optimize freshness with a resource-constrained two-hop relay. Zakeri et al. [3] study stochastic multi-source full-duplex relaying via CMDP, drift-plus-penalty and learning. The relay-assisted status-updating model [4] studies direct delivery and relaying of a simultaneously transmitted update using stationary age distributions. Finite-horizon sensor/relay energy scheduling [5] and energy-harvesting two-hop remote estimation [6] address related energy-error trade-offs. Wireless conformal calibration [7] predates our model; scarce-sample infinite intervals are a known statistical issue [8]. Our specific formulation compares direct adaptive modes and separate relay upload/forward decisions using a bounded numerical reconstruction utility and an occupied-slot denominator. These distinctions are based on the accessed system-model sections of [3,4] and indexed records/abstracts for other sources; some full texts were blocked. No exhaustive absence or patentability claim.

A closely related recent study by Kaya et al. (2026) [9] addresses semantic rate adaptation with outdated CSI using probabilistic SNR prediction and a distortion-constrained rate controller. Its evaluation includes measured commercial cellular SNR traces and real sensor streams. RIVA instead studies discrete measurement scheduling across direct and buffered relay actions under a hard energy budget, with calibration-startup and receiver-missingness diagnostics. The measured-channel evidence in [9] is stronger than our synthetic-radio evidence; we do not claim that delayed-CSI-aware semantic adaptation is novel or that RIVA outperforms that controller. This comparison is based on the publisher abstract and indexed record, not an exact reproduction.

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

### Final matched comparison (completed)

The uploaded riva_final_matched.json records source commit d5c37da7e193a5c1f44eee7ead7ce6ee27ce1d3b, SHA256 3c00baa27625538dd46186fc5f91057c79e55bf7f4a06e8d959401c7a55b2223, reference CSV SHA256 2090c7986bc67936ce1686e16a80c6d32b3e6b943ccd4294f8682ce0883c5c8a, chronological cutoff 2025-09-15T05:00:00+00:00, and a dirty worktree. Seeds 14–33, six policies, three scenarios, ten episodes per group per seed, 20 slots per episode, budget 20. QR-DQN configured for 300 training episodes per seed/scenario (18,000 total configured; training traces not supplied). 3,600 evaluation episodes, 72,000 slots, 143,496 arrivals, 143,892 reconstruction targets. Each scenario/policy group has 7,972 arrivals and 7,994 reconstruction targets. All paired starts, arrivals and targets match. Recomputed 18 groups' arrivals, useful ratios, loss, missingness, energy and energy/useful, and all 75 paired seed bootstrap differences and intervals (2,000 draws, RNG 2026); all matched stored results within floating tolerance. Zero observed violations of expected episode identities, packet/slot/wait accounting, energy budget, useful count, reconstruction decomposition, relay/direct accounting and OMA restriction. This is a stored-result audit, not a simulator rerun.

| Scenario | Policy | Useful | Loss | Energy/useful | Mean delay (min) | Missing |
|---|---|---:|---:|---:|---:|---:|
|Normal|RIVA|6003|.000560679|.643127|30.0000|1|
|Normal|Unnormalized|5994|.001188449|.644116|30.0124|6|
|Normal|Greedy|6016|.000669525|.641449|30.0442|2|
|Normal|AoI|6001|.000556682|.643328|30.0026|1|
|Normal|QR-DQN|4548|.042522265|.852249|34.9600|333|
|Normal|OMA-only|6018|.000670532|.640811|30.0000|2|
|Severe|RIVA|2873|.002446519|1.329635|30.3615|10|
|Severe|Unnormalized|2873|.002446519|1.329635|30.3615|10|
|Severe|Greedy|2823|.007095983|1.349759|38.2658|44|
|Severe|AoI|2871|.002456871|1.325664|30.2394|10|
|Severe|QR-DQN|2240|.074452218|1.526277|59.7506|579|
|Severe|OMA-only|2875|.002430702|1.322139|30.3574|10|
|Extreme|RIVA|1080|.014370577|2.272778|30.8450|94|
|Extreme|Unnormalized|1080|.014370577|2.272778|30.8450|94|
|Extreme|Greedy|1096|.020223875|2.622245|53.5727|137|
|Extreme|AoI|1081|.014629650|2.270833|30.8682|96|
|Extreme|QR-DQN|893|.132971568|2.788567|63.2255|1040|
|Extreme|OMA-only|1079|.017285838|2.261260|30.9143|117|

Relative to matched Greedy, severe/extreme pooled loss decreases 65.52%/28.94%, conditional mean delay decreases 20.66%/42.42%, and energy/useful decreases 1.49%/13.33%. Severe useful delivery increases by 50 packets, extreme decreases by 16. Paired seed mean loss differences (RIVA minus Greedy) with descriptive 95% percentile bootstrap intervals: severe -0.00464611 [-0.00978338,-0.00057966], extreme -0.00584931 [-0.01150120,-0.00096557]. Extreme energy/useful difference -0.36016545 [-0.41966093,-0.30414616], useful ratio difference -0.00200765 [-0.00377493,-0.00048596]. Conditional mean delay is descriptive; no paired delay interval in the report. QR-DQN has four extreme no-delivery episodes with undefined delay/AoI; RIVA has none. QR-DQN pooled loss reductions 98.68%, 96.71%, 89.19% across scenarios, but comparison is limited to this training budget/reward and not evidence of state-of-the-art RL superiority. For RIVA versus AoI, all three paired pooled-loss intervals include zero; no demonstrated advantage or equivalence.

Normalization ablation: 196/200 normal episode records match across all non-policy fields, and all 200 severe plus all 200 extreme records match exactly. Normal useful delivery gains nine packets, relay attempts decrease from eight to zero, and missing targets decrease from six to one. Normal paired useful ratio difference +0.001125 [0.000125,0.002625], loss difference -0.00062730 [-0.00162759,0], energy/useful difference -0.00100715 [-0.00235586,-0.00011854]. The large relative normal loss reduction (52.82%) reflects a small absolute change and sparse missingness. No degraded-condition benefit of normalization is demonstrated. No action-level identity claim follows from episode-level equality. OMA-only remains competitive: normal useful delivery exceeds RIVA by 15, severe by two, extreme trails by one; all three paired pooled-loss intervals include zero. Adaptive NOMA/RSMA therefore have no demonstrated consistent pooled reconstruction advantage under these assumptions. RIVA mode counts normal 2821/228/0, severe 2543/278/42, extreme 1766/140/22 (OMA/NOMA/RSMA). Extreme RIVA relay attempts two, deliveries zero; Greedy attempts 352, delivers 13. These are policy-level trade-offs, not causal isolation of receiver utility or relay avoidance.

The paired bootstrap uses seed clusters, unadjusted intervals across multiple comparisons, shared historical data and inspected chronological holdout; it cannot establish independent field validity or formal equivalence. Retain the implemented algorithm as a studied reference, not a proven improvement over all competing schedulers. Do not introduce another exploratory algorithm to manufacture novelty. Reframe the study as empirical and seek coauthor/mentor assessment of journal fit and sufficient contribution before submission.

**Numerical reproducibility.** A user-run repeat of the full final benchmark from the recorded clean detached checkout (commit d5c37da7e193a5c1f44eee7ead7ce6ee27ce1d3b) returned a passing verification report: all 3,600 episode records, 18 aggregate records and 75 paired comparisons matched within relative tolerance 10^-9 and absolute tolerance 10^-12, with zero reported discrepancies. The comparator checks the recorded commit, clean rerun status, input SHA-256 digests, configuration and Python/NumPy/PyTorch versions. Original dataset digests matched the user-supplied PowerShell output, and the regression suite reported 283 passed tests and four FastAPI deprecation warnings. The report and original output digest were inspected; the raw reproduced JSON and full dependency freeze were not supplied for independent rechecking. Thus this is same-machine numerical reproducibility based on the supplied verification report, not independent third-party reproduction. Exact byte equality is neither claimed nor required. No inference about novelty or physical validity follows from this result.

## VI. Limitations and discussion

No field radio data, measured joules, physical RIS validation, pilot overhead or packet-error calibration; ideal two-stream rate model and full post-slot CSI. Known Markov parameters are simulator assumptions. External receiver interval evaluations are zero at unseen station; no coverage claim there. Repeated episodes share overlapping historical windows; five seeds cannot substitute for independent sites. The Potomac dataset metadata indicates approved-only ingestion and matching hashes, but raw CSV and database were not supplied for independent verification. The original benchmark records a dirty working tree; the subsequent clean-checkout reproduction report indicates numerical agreement. Archive raw rerun output and full dependency freeze for independent audit. No claim of global optimality, stable queue under arbitrary loads, universal superiority, flood-event forecasting or emergency deployment. The limited QR-DQN baseline does not establish convergence or state-of-the-art RL performance. Exact reproduction of published baselines would require matching their original models; our comparisons are common-platform adaptations. The completed mode ablation does not establish a consistent pooled reconstruction benefit for adaptive NOMA/RSMA. The final evaluation uses 20 simulator seeds on an already inspected chronological holdout; independent radio and additional untouched hydrology data remain absent.

## VII. Conclusion

RIVA provides a specific low-complexity scheduling formulation and a reproducible candidate framework to study receiver reconstruction under degraded simulated channels. The completed experiments expose a reproducible calibration-startup bottleneck and show a meaningful trade-off against matched Greedy on independent hydrological replay. Competitive AoI and warm calibration results limit the claim. The isolated slot-index comparison establishes only a small normal-condition benefit and no observed degraded-condition gain. A clean-checkout numerical reproduction has been reported successfully; the raw rerun output and full dependency freeze should be archived, and full-text novelty assessment and coauthor review remain prerequisites to submission. The manuscript should emphasize the controlled empirical findings and qualify algorithmic novelty.

## Statements and Declarations (author confirmation required)

Funding: [confirm funding sources or no funding]. Competing interests: [confirm financial and non-financial interests]. Author contributions: [confirm individual roles]. Data and code availability: [provide approved USGS dataset identifiers, replay metadata, preserved inputs and archived outputs; specify repository access and release conditions]. Ethics approval and consent: [confirm applicability]. Prior related publication: [provide conference citation and overlap statement, if applicable].

Methods disclosure: Generative AI assistance was used in drafting, experimental code development, analysis and literature screening. The human authors must verify all scientific claims, numerical results, references, code and disclosures and approve the final manuscript. The extent of assistance must be checked by the authors for completeness before submission.

## References (working bibliography; verify full publication metadata before submission)

[1] Wang and Hirche, Value of Information in Remote Estimation Subject to Delay and Packet Dropouts, 2023. https://doi.org/10.1109/CDC49753.2023.10384193
[2] Gu et al., Optimizing Information Freshness in Two-Hop Status Update Systems under a Resource Constraint. https://arxiv.org/abs/2007.02531
[3] Zakeri, A., Moltafet, M., Leinonen, M., and Codreanu, M. (2024). Minimizing the AoI in resource-constrained multi-source relaying systems: Dynamic and learning-based scheduling. IEEE Transactions on Wireless Communications, 23(1), 450–466. https://doi.org/10.1109/TWC.2023.3278460
[4] Age of Information in Relay-Assisted Status Updating Systems. https://arxiv.org/abs/2107.01833
[5] Optimal Sensor and Relay Nodes Power Scheduling for Remote State Estimation with Energy Constraint. https://doi.org/10.3390/s20041073
[6] Optimal transmission scheduling for remote state estimation in CPSs with energy harvesting two-hop relay networks. https://www.sciencedirect.com/science/article/pii/S0005109823001152
[7] Cohen, K. M., Park, S., Simeone, O., and Shamai, S. (2023). Calibrating AI models for wireless communications via conformal prediction. IEEE Transactions on Machine Learning in Communications and Networking, 1, 296–312. https://doi.org/10.1109/TMLCN.2023.3319282
[8] Pasche, O. C., Lam, H., and Engelke, S. (2026). Extreme conformal prediction: Reliable intervals for high-impact events. Extremes, 29, 129–155. https://doi.org/10.1007/s10687-026-00536-9

[9] Kaya, O., Karabulut, M. A., Eyüpoğlu, C., & Karakuş, O. (2026). Prediction-aided adaptive semantic communication for IoT sensor streams under outdated channel state information. Sensors, 26(19), 6124. https://doi.org/10.3390/s26196124

Data sources: USGS 08176500, 08168500 and 01638500. Include exact downloadable dataset records, dates, parameter codes, quality policies, and code/data availability statement after preserving provenance.
