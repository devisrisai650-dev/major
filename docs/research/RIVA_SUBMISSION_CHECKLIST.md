# Submission preparation — 2026-12-12

Provisional target: Wireless Networks (Springer Nature), https://link.springer.com/journal/11276 . Publisher lists SCIE and Scopus; scope includes network performance and protocol analysis. Hybrid journal; confirm choice and any charges with corresponding author. No acceptance guarantee. Alternative Sensors (https://www.mdpi.com/journal/sensors; open-access APC) or Journal of Simulation if simulation-method contribution fits. Do not submit simultaneously.

Official guidelines https://link.springer.com/journal/11276/submission-guidelines : 20 pages excluding figures and bibliography, 10-point Times New Roman, double-spaced, standard margins, abstract 150–250 words, 4–6 keywords, decimal headings, numbered citations and editable source; mathematical LaTeX allowed. Statements and Declarations, author contribution and competing interests, data availability; document substantive LLM use in Methods and verify all outputs. Authors must approve manuscript. Check potential overlap with any related conference paper; disclose and cite prior work and explain new material; seek editor guidance if necessary. Obtain mentor/coauthor review of originality and authorship before submission.

## New literature check

Kaya, Karabulut, Eyüpoğlu and Karakuş (2026), Sensors 26(19), 6124, https://doi.org/10.3390/s26196124 (published 27 Sep 2026) uses predicted SNR distributions to control semantic coding rate under delayed CSI, with real sensor streams and measured cellular SNR. Relevant overlap; distinguish RIVA's discrete direct/relay packet scheduling and startup/capacity diagnosis. Publisher abstract and indexed record checked; full-text retrieval incomplete. Han et al. (2020), https://doi.org/10.3390/s20041073, energy-constrained relay remote estimation; Wang and Hirche (2023), https://doi.org/10.1109/CDC49753.2023.10384193, VoI-triggered transmission; Zakeri et al., https://doi.org/10.1109/TWC.2023.3278460, AoI relay scheduling; wireless conformal prediction https://arxiv.org/abs/2212.07775. No first-ever novelty claim. Full-text comparison and final bibliography remain open.

## Clean verification (PowerShell)

From existing repository, do not reset, stash or delete local changes. Create separate worktree of the actual final evaluation source commit recorded in uploaded report:
    
    git worktree add --detach ..\riva-repro d5c37da7e193a5c1f44eee7ead7ce6ee27ce1d3b

From existing repository, record active environment and reference and external CSV hashes:

    python -m pip freeze | Out-File -Encoding utf8 riva_environment_freeze.txt
    Get-FileHash datasets/reference/observations.csv -Algorithm SHA256
    Get-FileHash datasets/external_01638500/observations.csv -Algorithm SHA256

Expected SHA256 (case insensitive): reference 2090c7986bc67936ce1686e16a80c6d32b3e6b943ccd4294f8682ce0883c5c8a; Potomac 9ea3f3350163ced9419f1d0d5f9a221b01d3039732c89e6baae36449b1f850fb. Keep raw metadata and approved-data provenance. From new worktree, use existing virtual environment interpreter by absolute path (adjust to actual repository location):
    
    Set-Location ..\riva-repro
    & ..\part1\.venv\Scripts\python.exe -m pytest tests/ -q

If tests need local untracked datasets or fixtures, document the dependency rather than hiding it. A pass only verifies regression checks, not reproducibility of final numerical output. Compare dirty-run source diffs and imported assets, preserve exact environment, later reproduce a documented small subset if needed. No additional exploratory algorithm experiment. Do not treat output audits as simulator reruns. Worktree created by user locally, not by assistant. No submission or payment performed.

## Remaining gates
- Clean regression output and dataset hashes; environment freeze; raw CSV/metadata.
- Complete journal manuscript formatting, reproducible figures and source, exact references.
- Author affiliations, contributions, funding, conflicts, prior publication disclosure, data/code availability and substantive AI use confirmed by human authors.
- Coauthor/mentor evaluates whether empirical contribution meets target journal originality threshold given comparable AoI and null degraded-condition normalization ablation.
- Physical validation not done; simulation-only scope.

## Regression result received — 2026-12-12

User supplied pytest console output from D:\FloodAI\riva-repro using the existing part1 virtual environment: 283 passed, 4 warnings in 61.17 seconds. No failures reported. All four warnings are FastAPI on_event startup/shutdown deprecations (api.py lines 184 and 191 and two framework warnings). No algorithm or API changes are warranted for this regression result. The log supports a successful test run in the separate worktree, but does not itself contain HEAD or git status; confirm those before labeling the exact checkout independently reproduced. The final numerical benchmark has not been rerun on this checkout. Dataset bytes, exact input hashes, metadata, environment freeze, training trace availability and manuscript novelty review remain separate gates. No further exploratory algorithm experiments planned. Begin manuscript typesetting in parallel with these provenance checks.

## Provenance confirmation and numerical reproduction gate — 2026-12-12

User supplied PowerShell output: reference SHA256 2090c7986bc67936ce1686e16a80c6d32b3e6b943ccd4294f8682ce0883c5c8a; Potomac SHA256 9ea3f3350163ced9419f1d0d5f9a221b01d3039732c89e6baae36449b1f850fb. Both match recorded input digests. Reproduction worktree HEAD d5c37da7e193a5c1f44eee7ead7ce6ee27ce1d3b and empty status --short reported. pip freeze command completed; actual environment listing has not been supplied. Together with 283 passed tests, source and input identity and regression consistency are supported by user logs. This is not independent full numerical reproduction. Original final JSON SHA256 3c00baa27625538dd46186fc5f91057c79e55bf7f4a06e8d959401c7a55b2223 verified again from uploaded bytes. Keep output outside the clean worktree. Re-run identical final configuration at that checkout with reference CSV read from original directory, existing interpreter, seeds 14–33, 10 episodes, 300 QR training episodes, 20 slots, budget 20, six default policies and three default scenarios. Compare all 3600 episode rows, 18 summary rows, 75 paired intervals keyed by identity; exact integers, relative float tolerance 1e-9 and absolute 1e-12; verify config, input hashes, source, versions and clean status. Preserve any discrepancies. Full rerun not performed by assistant. A subset is useful only as a subset reproduction, not full benchmark confirmation.

## Focused supplementary novelty screen

Searched direct/relay remote estimation, VoI, expected occupied slots, age-energy scheduling, delayed CSI and calibration startup. Closely related sources checked: Song, Gündüz and Choi (2024), https://arxiv.org/abs/2009.02716 (relay sampling/updating and AoI); https://doi.org/10.3390/s20041073 (finite-horizon energy-constrained relay remote estimation); Wang and Hirche (2023), https://ieeexplore.ieee.org/abstract/document/10384193 (VoI under delay and dropouts); https://doi.org/10.3390/e23121572 (AoII with imperfect CSI); Cohen et al., https://arxiv.org/abs/2212.07775 (wireless conformal calibration); https://doi.org/10.1007/s10687-026-00536-9 (small-sample infinite intervals); Kaya et al., https://doi.org/10.3390/s26196124 (2026 prediction-aided semantic rate adaptation; indexed full-text sections explicitly identify point-to-point evaluation, as opposed to RIVA packet scheduling across direct/relay options). Additional overlap: https://doi.org/10.1049/cmu2.12633 (age-aware energy-constrained relay strategy), https://doi.org/10.1049/cmu2.70054 (STAR-RIS freshness and energy transfer), https://doi.org/10.1007/s44443-026-01024-7 (single-relay freshness/energy trade-off). Some full-text retrieval failed; no systematic database coverage or patent claim review completed. Do not claim world's first, unique architecture or new conformal theory. Specific integrated heuristic and matched empirical diagnosis remain defensible as contributions, but final ablation found no normalization advantage under severe/extreme conditions, and AoI remains competitive. The absence of an exact match in this search cannot prove priority. A full reproducibility pass will not change that novelty conclusion.


## Numerical reproduction report received — 2026-12-12

The user supplied riva_reproduction_report.json. The assistant inspected its complete contents and computed SHA256 b384d459b14fd6cdb3a3002803ac7341e659242fd3ac5439b6350c46f51e738c. It reports pass=true, difference_count=0, 3600/3600 episode identities, 18/18 summary identities, and 75/75 paired-comparison identities matched. Relative tolerance 1e-9, absolute tolerance 1e-12. Original JSON SHA256 3c00baa27625538dd46186fc5f91057c79e55bf7f4a06e8d959401c7a55b2223 independently recomputed from the original uploaded bytes and matches report; reported rerun SHA256 cc4f9aea56d422b95c51dd8a799959705b703c9b9fbd16d78d013d6347bf500b. The assistant inspected the supplied comparator implementation: it checks reported source commit, clean rerun git status, input digests, experiment configuration (excluding path differences), Python/NumPy/Torch versions, and keyed episode, aggregate and paired-comparison records. The raw rerun JSON is not available in the assistant runtime, so its digest and comparisons have not been independently recomputed here. Based on the user-run verification report and previously supplied clean-checkout logs, the final benchmark is numerically reproducible on the same machine/environment within the stated tolerances; this is not independent third-party reproduction or byte-identical output. Archive both raw JSON files, comparator, report, environment freeze, raw CSVs and metadata. No additional algorithm experiment required. Novelty, exact dataset provenance and physical validation remain distinct limitations; do not claim first-in-literature priority or deployment validity.
