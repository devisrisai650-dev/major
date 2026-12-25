# Repository layout and migration

This cleanup changes imports, paths and documentation. It keeps the mathematical models, scheduler rules, experimental parameters and recorded results intact.

## Running the project

Run commands from the repository root, using the project Python environment.

```sh
python -m pytest -q
python -m uvicorn api:app --reload
python -m experiments.benchmark_riva --help
python -m experiments.train_flood_rise --help
python -m experiments.usgs_replay --help
```

The entry points `api.py`, `main.py`, `runtime.py`, the two Streamlit dashboards and the Windows launcher stay at the root. The experiment scripts now run as modules. Library imports use `from floodai.<module> import ...`. Services and the web directory retain their locations.

## Research preservation

The pre-cleanup research revision is [34365c17](https://github.com/devisrisai650-dev/major/tree/34365c17b64f72ee804472b61a5bad47c5b1b685). Use this exact revision when following historic commands or validating earlier source hashes. Earlier tests and results are evidence for their original revisions. No new experiment performance claim is made by this layout change.

Four scratch artifacts in work/ and three populated-directory placeholder files are removed from the active tree. Original files remain recoverable at the pre-cleanup revision. Reference datasets, models, test files and published results are retained. Local generated files are ignored by Git. The tracked water-level data remains under data/.

## Moved files

| Previous location | New location |
| --- | --- |
| `FLOOD_RISE_SHOWCASE.md` | `docs/guides/FLOOD_RISE_SHOWCASE.md` |
| `RIS_SIMULATION_GUIDE.md` | `docs/guides/RIS_SIMULATION_GUIDE.md` |
| `adaptive_access.py` | `floodai/adaptive_access.py` |
| `adaptive_conformal.py` | `floodai/adaptive_conformal.py` |
| `audit_channel_capacity.py` | `experiments/audit_channel_capacity.py` |
| `audit_riva_v3_capacity.py` | `experiments/audit_riva_v3_capacity.py` |
| `benchmark_energy_rise.py` | `experiments/benchmark_energy_rise.py` |
| `benchmark_forecasting.py` | `experiments/benchmark_forecasting.py` |
| `benchmark_riva.py` | `experiments/benchmark_riva.py` |
| `benchmark_riva_context.py` | `experiments/benchmark_riva_context.py` |
| `benchmark_riva_costed_feedback.py` | `experiments/benchmark_riva_costed_feedback.py` |
| `benchmark_riva_final.py` | `experiments/benchmark_riva_final.py` |
| `benchmark_riva_mask_ablation.py` | `experiments/benchmark_riva_mask_ablation.py` |
| `benchmark_riva_startup.py` | `experiments/benchmark_riva_startup.py` |
| `channel_simulator.py` | `floodai/channel_simulator.py` |
| `cnoma.py` | `floodai/cnoma.py` |
| `communication_stress.py` | `experiments/communication_stress.py` |
| `cooperative_historical_rise.py` | `floodai/cooperative_historical_rise.py` |
| `core_baselines.py` | `floodai/core_baselines.py` |
| `distributional_agent.py` | `floodai/distributional_agent.py` |
| `docs/ARCHITECTURE.md` | `docs/development/ARCHITECTURE.md` |
| `docs/ARCHITECTURE_HARDENING.md` | `docs/development/ARCHITECTURE_HARDENING.md` |
| `docs/CHANGELOG_AND_OPEN_ITEMS.md` | `docs/development/CHANGELOG_AND_OPEN_ITEMS.md` |
| `docs/CORE_VALIDATION.md` | `docs/validation/CORE_VALIDATION.md` |
| `docs/LIVE_RELEASE.md` | `docs/development/LIVE_RELEASE.md` |
| `docs/ORCHESTRATOR_STRESS_RESULTS.md` | `docs/validation/ORCHESTRATOR_STRESS_RESULTS.md` |
| `docs/PROJECT_CHECKPOINT_2026-12-09.md` | `docs/development/PROJECT_CHECKPOINT_2026-12-09.md` |
| `docs/RIVA_CONTEXT_DECISION.md` | `docs/research/RIVA_CONTEXT_DECISION.md` |
| `docs/RIVA_CONTEXT_RESEARCH.md` | `docs/research/RIVA_CONTEXT_RESEARCH.md` |
| `docs/RIVA_CORE_FREEZE.md` | `docs/research/RIVA_CORE_FREEZE.md` |
| `docs/RIVA_ENERGY_VALIDATION.md` | `docs/research/RIVA_ENERGY_VALIDATION.md` |
| `docs/RIVA_EXTERNAL_VALIDATION.md` | `docs/research/RIVA_EXTERNAL_VALIDATION.md` |
| `docs/RIVA_FINAL_RESEARCH_GATE.md` | `docs/research/RIVA_FINAL_RESEARCH_GATE.md` |
| `docs/RIVA_JOURNAL_DRAFT.md` | `docs/research/RIVA_JOURNAL_DRAFT.md` |
| `docs/RIVA_LIMITATION_REGISTER.md` | `docs/research/RIVA_LIMITATION_REGISTER.md` |
| `docs/RIVA_LITERATURE_COMPARISON.md` | `docs/research/RIVA_LITERATURE_COMPARISON.md` |
| `docs/RIVA_POTOMAC_AND_COSTED_FEEDBACK.md` | `docs/research/RIVA_POTOMAC_AND_COSTED_FEEDBACK.md` |
| `docs/RIVA_PRIOR_ART_SCREEN.md` | `docs/research/RIVA_PRIOR_ART_SCREEN.md` |
| `docs/RIVA_RESEARCH.md` | `docs/research/RIVA_RESEARCH.md` |
| `docs/RIVA_STARTUP_FINDINGS.md` | `docs/research/RIVA_STARTUP_FINDINGS.md` |
| `docs/RIVA_STARTUP_VALIDATION_DECISION.md` | `docs/research/RIVA_STARTUP_VALIDATION_DECISION.md` |
| `docs/RIVA_SUBMISSION_CHECKLIST.md` | `docs/research/RIVA_SUBMISSION_CHECKLIST.md` |
| `docs/RIVA_V3_CAPACITY_FINDINGS.md` | `docs/research/RIVA_V3_CAPACITY_FINDINGS.md` |
| `docs/RIVA_V3_RADIO.md` | `docs/research/RIVA_V3_RADIO.md` |
| `docs/RIVA_V3_THEORY_AND_NOVELTY.md` | `docs/research/RIVA_V3_THEORY_AND_NOVELTY.md` |
| `docs/SCENARIO_LAB.md` | `docs/development/SCENARIO_LAB.md` |
| `docs/V4_VALIDATION.md` | `docs/validation/V4_VALIDATION.md` |
| `docs/VALIDATION_AND_FIELD_READINESS.md` | `docs/validation/VALIDATION_AND_FIELD_READINESS.md` |
| `download_historical_data.py` | `experiments/download_historical_data.py` |
| `energy_historical_rise.py` | `floodai/energy_historical_rise.py` |
| `evaluate_access_modes.py` | `experiments/evaluate_access_modes.py` |
| `evaluate_orchestrator.py` | `experiments/evaluate_orchestrator.py` |
| `evaluate_ris_agent.py` | `experiments/evaluate_ris_agent.py` |
| `fade_forecaster.py` | `floodai/fade_forecaster.py` |
| `flood_rise_core.py` | `floodai/flood_rise_core.py` |
| `flood_rise_environment.py` | `floodai/flood_rise_environment.py` |
| `freshness_forecaster.py` | `floodai/freshness_forecaster.py` |
| `historical_freshness.py` | `floodai/historical_freshness.py` |
| `historical_queued_rise.py` | `floodai/historical_queued_rise.py` |
| `metrics-server.yaml` | `deployment/optional/metrics-server.yaml` |
| `multi_packet_rise.py` | `floodai/multi_packet_rise.py` |
| `orchestrator_agent.py` | `floodai/orchestrator_agent.py` |
| `outputs/REFERENCE_RESULTS.md` | `docs/validation/REFERENCE_RESULTS.md` |
| `outputs/VALIDATION_REPORT.md` | `docs/validation/VALIDATION_REPORT.md` |
| `peer_reliability.py` | `floodai/peer_reliability.py` |
| `plot_results.py` | `experiments/plot_results.py` |
| `queued_flood_rise.py` | `floodai/queued_flood_rise.py` |
| `receiver_information_value.py` | `floodai/receiver_information_value.py` |
| `receiver_uncertainty.py` | `floodai/receiver_uncertainty.py` |
| `relay_continuation.py` | `floodai/relay_continuation.py` |
| `ris_agent.py` | `floodai/ris_agent.py` |
| `ris_environment.py` | `floodai/ris_environment.py` |
| `riva_context_feedback.py` | `floodai/riva_context_feedback.py` |
| `riva_costed_feedback.py` | `floodai/riva_costed_feedback.py` |
| `riva_policy.py` | `floodai/riva_policy.py` |
| `riva_radio_environment.py` | `floodai/riva_radio_environment.py` |
| `riva_slot_policy.py` | `floodai/riva_slot_policy.py` |
| `run_external_riva.py` | `experiments/run_external_riva.py` |
| `semantic_scheduler.py` | `floodai/semantic_scheduler.py` |
| `semantic_transmission.py` | `floodai/semantic_transmission.py` |
| `train_channel_model.py` | `experiments/train_channel_model.py` |
| `train_flood_rise.py` | `experiments/train_flood_rise.py` |
| `usgs_continuous.py` | `experiments/usgs_continuous.py` |
| `usgs_replay.py` | `experiments/usgs_replay.py` |
