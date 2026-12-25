# RIVA focused literature comparison — 2026-12-12

## Decision

Freeze the evaluated implementation. The reproducible empirical study is the paper's contribution, not a claim of first-in-literature VoI, AoI, RIS, relay scheduling or conformal calibration. The final 20-seed ablation found identical severe/extreme episode records with and without occupied-slot normalization. AoI remained comparable; OMA-only was also competitive. Do not retune to find positive results.

## Search record and comparison

Focused public-web searches used combinations of remote estimation, value of information, direct/relay scheduling, occupied slots, age of information, energy constraint, delayed CSI, channel calibration, infinite conformal intervals and sensor reconstruction. The following records were accessible at least in indexed form. This is a targeted screen, not exhaustive IEEE/Scopus indexing, full-text systematic review, patent claim review, or legal opinion.

| Work and stable identifier | What the retrieved source establishes | Distinction of evaluated RIVA | Evidence accessed |
|---|---|---|---|
| Wang and Hirche (2023), https://doi.org/10.1109/CDC49753.2023.10384193 | VoI-driven transmission of local estimates under delay and loss | Bounded numeric reconstruction change in a shared direct/relay action index | IEEE abstract and TUM metadata |
| Han, Cui and Liu (2020), https://doi.org/10.3390/s20041073 | Finite-energy sensor/relay power scheduling to reduce remote estimation covariance; relay transmission delay simplified | Explicit slot costs of upload/forward and discrete direct choices; empirical measurement reconstruction | Indexed full-text model and method excerpts; direct PMC retrieval blocked |
| Li et al. (2019), https://doi.org/10.1016/j.isatra.2018.11.043 | Relay-assisted control with limited power; offline and online scheduling | Different measured quantity and action model; no claim to originate constrained relay scheduling | Abstract |
| Zakeri et al. (2024), https://doi.org/10.1109/TWC.2023.3278460 | Stochastic multisource relaying under resource constraints, AoI objective, dynamic and learning methods | Hard episode budget, bounded numerical loss and startup/missingness analysis | University repository record, arXiv abstract; HTML full-text retrieval failed |
| Cohen et al. (2023), https://doi.org/10.1109/TMLCN.2023.3319282 | Conformal uncertainty calibration for wireless models | Explicit empirical availability-conditioned residual history coupled to action feasibility; no guarantee claimed for temporally dependent or startup samples | arXiv abstract and institutional bibliographic records |
| Pasche, Lam and Engelke (2026), https://doi.org/10.1007/s10687-026-00536-9 | Infinite intervals when confidence is high relative to calibration size; extreme-value method to address this | RIVA quantifies the transmission/missingness consequences of an infinite-margin mask and tests a provisional zero-margin treatment, not a coverage-preserving conformal solution | Publisher abstract, metadata, accessible appendix excerpts; main text subscription-limited |
| Kaya et al. (2026), https://doi.org/10.3390/s26196124 | Distribution-aware semantic coding-rate selection under delayed CSI; real sensor and commercial cellular SNR logs | Direct/relay discrete scheduling, startup and relaxed capacity diagnostics; RIVA RF evidence is weaker because synthetic | Indexed abstract, method/results excerpts; direct publisher retrieval failed |
| Multi-hop sensor network scheduling for optimal remote estimation, https://www.sciencedirect.com/science/article/abs/pii/S0005109821000182 | Joint average estimation error and energy objective | Different traffic/model, bounded reconstruction and direct/access candidate set; no claim to originate error-energy trade-off | Indexed abstract |

No row establishes that every other paper omits a given feature. RIVA is not demonstrated superior to any exact reproduced published algorithm in this matrix. Greedy, AoI and QR-DQN are common-platform experimental baselines. A further publication-quality full-text review by human authors should examine closest papers' action models, constraints, objective, uncertainty information and ablations. Prior patent leads remain a separate preliminary screen; do not assert patentability.

## Claim-to-evidence matrix

| Claim | Evidence | Decision |
|---|---|---|
| Infinite sample-based SNR margin blocks dependent direct actions until nine qualifying residuals for alpha=.1 | Exact quantile-rank condition in code | Retain as implementation-specific observation, not a general new conformal theorem |
| Startup recovery on independent Potomac replay | 215 to 292 useful packets/1971, loss .253018 to .028464; additional total energy 31.66% | Retain; conditional calibration and missingness caveats |
| Reconstruction-energy trade-off versus matched Greedy | 20-seed severe/extreme loss reduction 65.52%/28.94%, extreme useful count 1080 vs 1096; paired intervals in final report | Retain; not universal improvement |
| Occupied-slot normalization | +9 normal packets; all 400 severe/extreme paired episode records equal | Report null result; no central superiority claim |
| Adaptive access vs OMA-only | Pooled-loss intervals include zero across all three scenarios | Report inconclusive incremental benefit |
| Numerical reproducibility | User-run report: 3600/18/75 records matched, zero discrepancies; 283 regression tests | Same-machine within declared tolerances, not third-party reproduction |
| First-ever or patentable combination | Focused literature/patent screens incomplete | Not supported |
| Field RF reliability or measured joules | Synthetic RF and normalized costs only | Not supported |

## Paper positioning

The paper investigates when conservative channel feasibility masks suppress useful receiver updates, how much of the simulated capacity gap persists under relaxed constraints, and what reconstruction/energy trade-offs follow from matched scheduling policies. Present the RIVA mathematical index as a studied heuristic. Distinguish actual output audits, user-run reproducibility, and field validation. Retain all negative results.

## Submission gates

Wireless Networks guidelines checked at https://link.springer.com/journal/11276/submission-guidelines: 20 pages excluding figures and bibliography, 10-point Times New Roman, double spacing, standard margins, decimal headings, 150–250-word abstract, 4–6 keywords, numbered references, editable source, declarations and author approval. Springer recommends its LaTeX template for mathematical papers. Author details and disclosures require human confirmation. Prior related conference work must be cited and overlap assessed; no simultaneous submissions. Full-text comparison, final bibliographic metadata, raw rerun archive, and coauthor/mentor novelty and fit review remain. No new algorithm experiment is requested.
