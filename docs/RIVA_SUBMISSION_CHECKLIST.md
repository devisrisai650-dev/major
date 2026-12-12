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
