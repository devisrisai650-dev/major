# FLOOD-RISE RIVA research dashboard

Branch: flood-rise-dashboard. The frozen research baseline remains flood-rise-v2, tested core commit 855467198e298d8cb12759bc00de3f73db511b5a. No scheduler, calibration, channel-model, or policy source changes in this integration.

## Run locally

    git fetch origin
    git switch -c flood-rise-dashboard --track origin/flood-rise-dashboard
    python -m pytest tests/test_riva_lab.py -q
    python -m uvicorn api:app --host 127.0.0.1 --port 8000

If the local branch already exists, switch to it and pull instead. Open http://127.0.0.1:8000/riva-lab and sign in using an existing account. Live observations, existing messaging, legacy research lab and admin pages are preserved. Keep legacy advisory and warning email monitors disabled for local research testing unless intentionally configured.

The page calls the actual RIVA V3 environment and policies, using a 20-slot historical replay. Select reference held-out segment or external station, scenario, policy, budget, simulator seed and 0–4 calibration warm-up episodes. Warm-up is simulated, excluded from displayed metrics and follows the benchmark episode lifecycle. Default is cold start. Playback is of the returned trace, not live RF or a real-time observation feed.

Each slot exposes pre-decision observed channel matrix, uncertainty margins, candidate packets, feasible action counts and selected access parameters; post-decision delivery, buffer, receiver readings and remaining energy. Trace export is JSON. Visual paths are conceptual selected actions, not evidence of successful radio transmissions.

## Recorded benchmark files

Keep the original files at the repository root:
- riva_validation_v3.json
- riva_energy_10.json
- riva_energy_20.json
- riva_external_validation.json

The endpoint reads existing aggregate rows, checks basic experiment configuration, computes a file digest and exposes only the three matched policies. Missing or invalid reports produce a clear message. It never fabricates results. The external historical CSV must be present at datasets/external_08168500/observations.csv. No auto-download or data mutation from the dashboard.

## Acceptance

1. Run the new tests and full regression suite on the new branch.
2. Sign in, open RIVA lab, run normal and severe replay and step through all 20 slots.
3. Run partition: zero useful delivery and zero transmission energy.
4. Change policy and compare the same simulator seed, dataset, scenario, budget and warm-up.
5. Open recorded external results, export replay JSON, verify the displayed totals.
6. Verify unauthenticated endpoints return 401 and the existing live and messages pages still work.

New tests and browser behavior have not been executed in the assistant environment. Existing benchmark data files are not automatically copied to GitHub. The prior 255 passing tests refer to the frozen baseline, not this integration. No claim of field radio reliability, validated emergency warning or production readiness.
