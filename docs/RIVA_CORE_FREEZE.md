# FLOOD-RISE / RIVA research core freeze — 2026-12-11

## Tested baseline
User-reported PowerShell output: fast-forward from ed89c6c to 8554671 followed by python -m pytest tests/ -q: **255 passed, 4 warnings in 100.81s**. Warnings are FastAPI on_event startup/shutdown deprecations (api.py lines 179 and 185 and FastAPI internals), not failed tests. The assistant has not independently rerun the suite or inspected local uncommitted changes. The reported tested repository commit is 855467198e298d8cb12759bc00de3f73db511b5a. This document changes no executable source. Keep main untouched.

## Frozen primary configuration
Primary candidate: riva_slot_v3_no_lookahead (one future forwarding slot, not zero anticipation). Full RIVA V3 and Greedy V3 on the same radio architecture remain references. Preserve all earlier ablations and negative results. Both single-link OMA and availability-conditioned per-channel SNR calibration enabled. Existing utility weights .2/.3/.5, energy price .025, channel calibration alpha .1 and window 256, existing deadline 120 minutes, slot 15 minutes. Experiments at 10,20,40 normalized energy units per 20-slot episode; do not interpret as measured joules. No new neural training or tuning on external results.

## Evidence
See PROJECT_CHECKPOINT_2026-12-09.md, RIVA_V3_RADIO.md, RIVA_V3_THEORY_AND_NOVELTY.md, RIVA_ENERGY_VALIDATION.md and RIVA_EXTERNAL_VALIDATION.md. External replay compared five simulation seeds at budget 20, 450 episodes. Simplified RIVA versus matched Greedy: normal useful delivery 72.9689 vs 72.9188%, severe 33.4504 vs 33.2497%, extreme 9.6790 vs 9.8796%. Severe reconstruction loss .07855546 vs .10232624; extreme energy/useful 2.438549 vs 3.033452; severe delay 34.3563 vs 45.4679 min; extreme delay 35.1190 vs 60.2936 min. Architecture improvement is not evidence of optimizer superiority. No universal delivery improvement, physical reliability or scientific priority claim.

## Freeze status and remaining gates
Research algorithm and simulator source are frozen at the reported tested commit for subsequent frontend integration. This is not a claim of production readiness, field validation, verified dataset provenance or patentability. Preserve original reference and external CSVs, metadata, JSON results, source commit, clean/dirty working tree status and dependency versions locally; hash the actual inputs and outputs. Earlier benchmark JSON does not contain input hashes, so hashes made now cannot retrospectively prove the exact original inputs. Verify USGS metadata and approved-only replay settings. No receiver uncertainty intervals were evaluated on the external unseen station; radio calibration is a separate conditional metric. Synthetic radio, normalized energy, assumed availability times and full simulated channel feedback limit conclusions.

## Next work (separate from frozen core)
1. Capture local reproducibility evidence and retain original outputs without overwrite.
2. Inspect existing frontend/API and design a research dashboard consuming recorded results and simulator outputs without duplicating the scheduler. Keep historical replay, simulated communication and live official hydrological data explicitly separate. Never present simulated results as current flood conditions or emergency advice.
3. Run frontend/API regression and smoke checks after integration; use a separate branch or clearly isolated changes. Do not alter the frozen policy to improve dashboard results.
4. Complete systematic novelty/prior-art review, mode-specific ablations if making mode-specific claims, and journal manuscript. Broader geographic and measured-radio validation remain open. FastAPI lifespan migration is maintenance, not a reason to change frozen research behavior.
