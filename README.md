# FloodAI — RIS-CNOMA Flood Communication and Conservative Flood Monitoring Simulation

FloodAI is a reproducible research prototype that combines regional environmental inputs, conservative flood-assessment gating, semantic message selection, a virtual channel/RIS simulator, and multi-seed evaluation.


## Project folders

- [Algorithm and radio simulation code](floodai/) — RIVA, receiver state, access methods, channel simulator and scheduling.
- [Experiment runners](experiments/) — benchmarks, audits, training, data acquisition and replay. Run from the repository root with `python -m experiments.<module>`.
- [Journal results and model comparison](docs/riva-usgs-results/) — reviewer tables, figures and analysis scripts.
- [RIVA research and manuscript records](docs/research/) — method notes, prior art, submission and limitations.
- [Validation reports](docs/validation/), [guides](docs/guides/) and [development history](docs/development/).
- [Application services](services/), [web dashboards](web/), [tests](tests/), [configuration](config/), [reference data](data/) and [trained models](models/).
- [Kubernetes](k8s/), [monitoring](monitoring/) and [optional metrics server manifest](deployment/optional/).

The API and Windows launcher remain at the root. Local generated results go in `outputs/`, scratch runs in `work/` and downloaded replay data in `datasets/`. Previously published tables and figures stay under the journal results folder. See [repository migration](docs/REPOSITORY_LAYOUT.md) for old command names and the archived source revision.

## Safety and provenance boundary

- Flood assessment is **NOT_ASSESSED** unless verified official station-specific warning thresholds and fresh QC-passed gauge evidence are available.
- Weather and modeled river discharge are labeled by source and data type.
- CSV gauge data is historical replay, not a live gauge feed.
- Channel, SNR, latency, RIS effects, packet delivery and AoI are **software simulations**.
- The Rician K predictor is trained on synthetic data and is not field calibrated.
- The project does not establish radio-link availability or issue operational flood warnings.
- The dashboard supports a labeled synthetic fallback when live weather/discharge evidence or fresh gauge replay is unavailable. Synthetic fallback never qualifies as verified gauge evidence; official assessment remains NOT_ASSESSED.
- GET /api/health/readiness distinguishes readiness to run the simulation from readiness for operational flood warnings.

## Architecture

`weather/hydrology/gauge replay -> QC -> conservative assessment -> semantic priority -> rule-based orchestrator -> DRL RIS-CNOMA OR fixed-RIS CNOMA fallback OR safe wait -> simulated delivery/AoI -> API -> Docker/Kubernetes -> Prometheus/Grafana`

## Reproducible run order

Use the project virtual environment on Windows:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m experiments.train_channel_model --scenario baseline
.\.venv\Scripts\python.exe runtime.py --train-seeds 10 --train-episodes 250 --eval-seeds 5 --eval-episodes-per-seed 1 --steps 40
.\.venv\Scripts\python.exe -m experiments.plot_results
.\.venv\Scripts\python.exe main.py --region region_001 --seed 1234
.\.venv\Scripts\python.exe -m uvicorn api:app --reload
```

The default RIS inference path does not update the Q-table. Learning is opt-in through the `learn` flag.

## Policy orchestrator

The rule-based `orchestrator_agent.py` selects a supported communication-control path at every simulated transmission attempt:

- `drl_ris_cnoma`: delegates RIS/resource selection to the trained Q-learning policy when the observed feasible link is not classified as degraded.
- `fixed_ris_cnoma_fallback`: when the best observed feasible SNR is below the configurable 3 dB rule threshold, selects among feasible CNOMA actions while holding RIS configuration zero.
- `safe_wait`: uses the environment's wait action if the availability mask contains no feasible transmission action.

The internal pipeline records its reason, observed SNR summary, available-node count, chosen action and per-policy counts. CLI/research runs can inspect these values; the public dashboard API intentionally omits them. These rules are a transparent baseline, not a trained meta-agent. The 3 dB threshold is a simulation policy setting, not a validated radio threshold. The fixed-RIS fallback is a supported CNOMA configuration, not an OMA implementation. All decisions and link outcomes remain simulation-only, and the flood assessment stays `NOT_ASSESSED` unless its existing evidence and official-threshold requirements are met.

Compare the DRL-only controller against the rule-based orchestrator on paired seeded light/moderate/severe channel scenarios with:

```powershell
.\\.venv\\Scripts\\python.exe -m experiments.evaluate_orchestrator --seeds 5 --messages 20 --steps 40 --output outputs/orchestrator_comparison.csv
```

The episode CSV reports delivery, latency, policy-selection counts and outage exposure for each paired message. The run also writes a paired summary CSV (by default, `outputs/orchestrator_comparison_paired_summary.csv`) with DRL and orchestrated delivery rates, the orchestrated-minus-DRL paired delivery difference and a 95% paired-bootstrap confidence interval, latency differences, and fallback/safe-wait activation rates. A CI that includes zero does not establish a delivery benefit. The access-mode ablation also writes outputs/access_mode_ablation_summary.csv with seed-cluster 95% confidence intervals and paired delivery comparisons; if a paired interval includes zero, report “no benefit established.” The outage-stress experiment confirms the fallback paths activate, but the currently observed run does not show a delivery improvement; orchestration should not be described as more reliable without further evidence.

Reference stress-evaluation findings and limitations are recorded in [`docs/validation/ORCHESTRATOR_STRESS_RESULTS.md`](docs/validation/ORCHESTRATOR_STRESS_RESULTS.md). Re-run the experiment and inspect the generated paired summary before making any performance claim.\n\nRun the orchestrator tests with:

```powershell
.\\.venv\\Scripts\\python.exe -m pytest tests/test_orchestrator_agent.py -q
```

## Evaluation

The simulator compares:

- RIS-CNOMA Q-learning agent under partial/noisy/delayed observations
- random policy
- fixed-RIS policy (RIS configuration zero; waits if it is infeasible)
- initial-greedy locked-action policy (locks its first greedy action; waits if infeasible)
- myopic policy under noisy/delayed observations
- perfect-CSI oracle reference

The oracle is **not** the proposed system. It is an ideal reference that has perfect current channel information, so it helps quantify the performance gap caused by partial observability.

The evaluation uses at least 10 independent training seeds and disjoint evaluation seeds. Episode-level results are written to `outputs/ris_episode_results.csv`; aggregate means and seed-cluster bootstrap 95% confidence intervals are written to `outputs/ris_summary.csv`. Confidence intervals resample independent evaluation-seed clusters rather than treating repeated training-seed results on the same evaluation seed as independent. Priority-wise latency/AoI results are written to `outputs/ris_priority_summary.csv`, the learned-value 0.0 versus default-weight ablation is written to `outputs/ris_weight_ablation.csv`, per-training-seed episode rewards and epsilon values are written to `outputs/ris_training_curves.csv`, and run metadata is written to `outputs/experiment_metadata.json`. The training schedule decays epsilon to its configured floor by 80% of the requested episode count; `plot_results.py` generates reward and epsilon plots from the saved training CSV.

Metrics include delivery ratio, critical-message delivery, priority-weighted delivered messages per step, mean latency and SNR across attempted transmissions (including failed deliveries), Age of Information (AoI), CNOMA SIC success across attempted transmissions, RIS reconfigurations and reward. Because the evaluation currently uses only five independent evaluation seeds by default, confidence intervals may be wide and should be interpreted cautiously.

Results must be interpreted as simulated results. Whether the learned policy beats a baseline is determined from the generated CSVs, not from manually entered values.

## Channel model

`train_channel_model.py` generates a synthetic dataset and trains `models/xgboost_rician_model_v2.json`. The target is Rician K-factor in dB without a target floor. The script records the clipped-target fraction and documents the synthetic condition bands. Named generation scenarios are `baseline`, `urban_flood`, and `coastal_flood`; select one with `--scenario`.

If the required measured channel features are unavailable to the live pipeline, the predictor returns an explicit unavailable result instead of inventing inputs. The model path can be overridden with the `FLOODAI_CHANNEL_MODEL_PATH` environment variable.

## RIS-CNOMA communication model

The communication subsystem includes a two-user software CNOMA model. Each per-user input is post-noise SNR in dB from the channel simulator; the model uses normalized noise (1), so it does not add a second noise floor. Rain attenuation is applied once upstream when SNR is formed. The three power profiles are (weak-user share, strong-user share); shares are mapped to whichever logical user has the weaker/stronger channel, rather than fixed to user index. SIC succeeds when the strong-channel user can decode the weak user's stream at the configured SINR threshold. Packet delivery uses one threshold-outage rule (the critical stream must decode); the separate sigmoid channel score is retained only as a latency proxy, not a second delivery lottery. The feasibility tensor is named `cnoma_delivery_feasibility` because it is a deterministic threshold result, not a calibrated probability. This remains a software abstraction for reproducible research, not a modem implementation.

The channel simulator includes correlated fading, Rician components, rain attenuation, a Doppler term driven by simulated flow velocity, and a virtual RIS phase codebook. Configurable relay/node outages and recovery are included in the light/moderate/severe stress scenarios; during a total outage the action mask permits only the wait action. These outage probabilities are scenario assumptions, not measured failure rates. Environmental values perturb the simulation; they are not measurements of the radio channel.

## Access-mode ablation

Run `python -m experiments.evaluate_access_modes --seeds 10 --steps 200 --output outputs/access_mode_ablation.csv` to compare OMA without RIS, CNOMA without RIS, and RIS-CNOMA on the same seeded synthetic channel scenarios. This is a controlled **perfect-current-CSI physical-layer ablation**: it helps isolate the access-mode/RIS effect but is not a DRL-policy comparison, and its selection strategy is explicitly labeled `perfect_current_CSI_oracle`. The CI workflow runs this ablation and uploads the CSV with the other research outputs. No result from this experiment is a field measurement.

The internal communication pipeline computes a separate simulated link status. It is not used as a flood warning and is not returned by the user-facing dashboard API. Flood status remains conservatively gated by the existing official-threshold and QC rules.

### New research scenarios

- light, moderate and severe environmental/channel conditions
- rain attenuation
- Doppler variation
- CNOMA SIC success/failure
- partial observation versus perfect-CSI oracle


## Cloud-native deployment

The deployment layer packages the existing software-only pipeline with Docker and Kubernetes. FastAPI remains the application boundary; XGBoost and Q-learning remain the existing research components. Prometheus collects API/pipeline metrics and Grafana provides operational dashboards. Kubernetes provides health checks, replica management and CPU-based autoscaling. These technologies do not make the simulated wireless channel a physical radio system.

### Docker Compose

```powershell
docker compose up --build
```

- Dashboard/API: http://localhost:8000
- Prometheus: http://localhost:9090 (bound to localhost for operator access)
- Grafana: http://localhost:3000 (bound to localhost; Kubernetes anonymous access is disabled)

### Kubernetes

See `k8s/README.md`. With Docker Desktop Kubernetes enabled:

```powershell
docker build -t floodai-api:latest .
kubectl apply -f k8s/
kubectl -n floodai get pods
```

The HPA requires a Kubernetes metrics server. Production deployment also needs registry-backed images, TLS, authentication, secrets and persistent monitoring storage.

## API

Start:

```powershell
.\.venv\Scripts\python.exe -m uvicorn api:app --reload
```

Then open the local dashboard at the server root. The user-facing `POST /api/dashboard` accepts a region and selected local hour and returns only dashboard fields. The internal pipeline, synthetic scenario generator, semantic messages, orchestrator decisions, and simulated radio results are not included in that response. Interactive API documentation is disabled in the user-facing service.

## Limitations and future real-world work

A real deployment would require authoritative local warning thresholds, validated gauge ingestion, sensor QC and outage handling, field-calibrated channel data, measured radio hardware, regulatory/frequency planning, security, and operational validation with local disaster-management authorities. None of those are claimed by this software-only prototype.


## Local launch

On Windows with Docker Desktop running, use `run_floodai.ps1` to start the Compose services, wait for the API health check, and open the local dashboard at `http://localhost:8000/`. The launcher does not replace the scientific provenance boundaries: environmental assessment remains conservative and the communication/RIS layer remains software simulation.

## Validation checklist

Before treating a run as a reproducible project result:

1. Run `pytest -q` and `ruff check .`.
2. Train the synthetic channel model with an explicit named scenario.
3. Run the multi-seed RIS evaluation with disjoint training and evaluation seeds.
4. Inspect `outputs/orchestrator_comparison.csv`, `outputs/orchestrator_comparison_paired_summary.csv`, `outputs/ris_summary.csv`, `outputs/ris_priority_summary.csv`, `outputs/ris_weight_ablation.csv`, `outputs/ris_training_curves.csv`, and `outputs/experiment_metadata.json`.
5. Generate plots only from the CSV outputs.
6. Keep generated Q-tables, plots, and experiment CSVs separate from source/configuration commits unless a specific experiment artifact needs archival.
7. Never describe simulated channel, RIS, delivery, latency, AoI, or synthetic-model results as field measurements.

## Internal synthetic scenario generator

The seeded synthetic scenario generator remains a developer/research component for reproducible tests. It is not part of the user-facing dashboard, its router is not mounted on the public API, and synthetic time series are not returned to the browser. The dashboard presents only region selection, selected-hour weather, conservative flood assessment, environmental indicators, and data/system alerts. See [`docs/development/SCENARIO_LAB.md`](docs/development/SCENARIO_LAB.md) for the internal boundary and tests.


## Authentication, platform admin, and Gmail alerts

- Visit `/login` to register a regular user or sign in. Registration accepts an email address (Gmail works), requires a 10–128 character password, and requires email verification before login.
- There is no public admin registration. Configure `FLOODAI_ADMIN_EMAIL` and `FLOODAI_ADMIN_PASSWORD` to provision the single platform admin; the admin password must be at least 14 characters.
- The user dashboard is available only to an authenticated regular user. The admin dashboard at `/admin` and all `/api/admin/*` endpoints enforce the role on the server.
- The admin can inspect account counts, registered users, audit activity, backend configuration status, and the full internal pipeline response. Research communication metrics are explicitly simulation-only.
- User alert preferences default to enabled. Only verified, active users who have enabled email alerts are recipients. The app uses SMTP with a Google App Password; never use or commit your normal Gmail password.

### Local Docker setup

1. Copy `.env.example` to `.env`.
2. Set a unique `FLOODAI_ADMIN_EMAIL` and strong `FLOODAI_ADMIN_PASSWORD`.
3. Set `FLOODAI_SMTP_USER` to the sender Gmail and `FLOODAI_SMTP_APP_PASSWORD` to a Google App Password. Set `FLOODAI_EMAIL_FROM` to the sender address and `FLOODAI_BASE_URL` to the URL users will open.
4. Run `docker compose up --build` and open `http://localhost:8000/login`.

The SQLite database is persisted in a Docker named volume. The periodic alert monitor checks regions every five minutes when enabled. **It does not send an email for simulated or incomplete assessments.** The current prototype remains `NOT_ASSESSED` unless validated official thresholds and fresh QC-passed gauge evidence are configured. Automatic warning emails require a complete upstream assessment with explicit evidence flags and a stable event ID.

For production, use HTTPS and set `FLOODAI_COOKIE_SECURE=true`, protect SMTP/admin secrets with a secrets manager, and migrate SQLite to PostgreSQL before running multiple API replicas.