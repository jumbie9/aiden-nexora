# Aiden Nexora 2.6 — Autonomous learning and code evolution

This upgrade gives the Machine a continuous local feedback loop. It is not a general autonomous software developer, AGI or model-weight training system.

## Setup for an existing installation
1. Stop the previous version. Back up its entire data folder. Extract 2.6 to a new folder and copy the backup data into the new application directory if desired. Do not overwrite your only backup. Install using install_complete.bat as described in COMPLETE_INSTALLATION_GUIDE.md. Existing database tables migrate automatically.
2. Install Docker Desktop with Linux containers following the setup guide. Start Docker and run prepare_sandbox.bat (pulls python:3.12-slim). The sandbox needs no network when testing a candidate.
3. Run start_machine.bat and sign in at http://127.0.0.1:8000. Go to Admin Lab > Autonomous improvement.
4. Click Enable automatic updates and confirm the scope. Default: disabled until you authorize it once. The setting persists in SQLite; it is only active through the local Machine launcher and local Ollama configuration.
5. Click Run cycle now to test immediately. Otherwise the scheduler checks every 15 seconds and performs a cycle every 30 minutes. Keep the app running and computer awake. To change the interval: set NEXORA_EVOLUTION_SECONDS=1800 in Command Prompt before starting; minimum 300 seconds.
6. Inspect the cycle history, baseline and candidate scores and installed source. A successful candidate is installed automatically. No valid improvement means no code change; a missing Docker daemon or failed sandbox means no deployment.
7. Pause updates stops future cycles and prevents promotion of a candidate not already committed. Rollback in the manual ranking panel pauses the automatic engine and restores the previous revision.

## Learning loop
- Public research uses configured topics, fixed Wikipedia/arXiv sources, source provenance, and previously stored records. The scheduler prioritizes the oldest attempted topic, breaking ties by lower knowledge coverage. It remembers attempts across restarts. It does not crawl arbitrary websites or continually train model weights.
- Chat retrieves relevant records and related memories. On new chat answers, each source has Useful and Not useful buttons. Rate whether the source actually helped; this is a relevance judgment, not verification of truth. The app stores match-count/length features and your labels, not an additional copy of conversation text. Label at least one useful and one unhelpful source in the same answer for a comparative pair. Old chats without feature snapshots cannot be rated.
- The evolution engine derives within-conversation preference pairs, splits conversations deterministically into training and validation cohorts, and generates 24 bounded arithmetic Python ranking candidates. It selects on training only; the selected candidate must strictly improve at least one available validation score and not regress on others.
- Until there are actual ratings in a validation cohort, it uses a small synthetic benchmark, which prefers stronger overlap and concise evidence. This is a heuristic demonstration, not proof of answer quality. Feedback validation may be sparse, biased, or overfit across repeated cycles. The result labels distinguish synthetic and user-feedback scores.
- The generated source changes how cached public knowledge is ranked. It does not alter inference weights, image-generation models, security, restrictions, credentials, scheduler or its own evaluator.
- The candidate is validated as a single restricted arithmetic Python function (no imports, calls, file access, network, loops or arbitrary code). Docker tests bounded finite monotonic scores in a no-network, read-only, resource-limited Linux container. Automatic deployment writes only data/ranking.py and one previous revision (data/ranking.previous.py). Subsequent retrieval uses the new function without reboot.
- Post-activation verification checks the source hash, benchmark and basic retrieval. If that fails, the engine restores the previous code and pauses. On later cycles, if at least five held-out feedback pairs favor the previous code, it rolls back and pauses. It does not overwrite pending manual proposals. It cannot guarantee general model accuracy, safety or future improvement.
- The last 30 run reports are stored in SQLite. A copy of the entire data folder preserves code, ratings and history. Keep the original package and data backup.

## Operating modes
- Normal: start_machine.bat uses online public research + local text/image inference.
- Offline: start_machine_offline.bat disables live research, leaves cached library and local model inference available; evolution can use stored feedback and a pre-pulled Docker sandbox.
- Cloud: the automatic writer is unavailable by design. Use the existing cloud guide to test the browser UI and standard chat; do not expose Docker or enable the automatic writer on a cloud host.
- Manual: the existing controlled ranking code proposal feature remains available; a pending proposal prevents auto updates.

## Verification scope
Automated tests cover candidate selection, strict validation improvement, automated source replacement with mocked Docker, failed-sandbox rejection, rollback, pause, manual proposal protection, authenticated feedback and cloud restriction. No live Docker execution, real GPU generation, actual Ollama weights, Windows installation or visual browser test performed. Real-world usefulness of the evolving ranking is not established by the synthetic benchmark.
