# Aiden Aether 4.14 — Render startup repair

The uploaded repository snapshot (commit b24e1777a4a97b7fa6f5665f2b19edb4ca21e1f2) contained metacognitive tests and integration but omitted nexora/metacognition.py. Python compiled the available files but could not import main.py.

## Update the existing GitHub repository

Extract this ZIP. For the smallest safe deployment change, upload the following complete files to the **same branch Render is currently connected to**:

1. `nexora/metacognition.py` — new file in the nexora directory.
2. `nexora/store.py` — replace existing file in that same directory (creates the persistent self-model table).
3. `Dockerfile` — replace the existing file at the repository root (adds an isolated build-time import and database initialization test).

Keep your existing Render environment variables and secrets. No requirement or model change is needed. Commit the changes, wait for automatic deployment or manually select Deploy latest commit. If using the GitHub website, upload the two Python files while inside nexora; return to the repository root before uploading Dockerfile. Do not upload the ZIP itself or nest the extracted project inside the repository. If using Git, copy the indicated files into your checkout, commit, and push normally.

A deployment can discard data on ephemeral hosting. If possible, export your current site's backup before deploying. Keep existing backups and do not commit data, passwords, API keys, model weights, or photos.

After deployment, check `/healthz` on your existing Render service: expected status ok, version 4.14, profile cloud. Sign into the app, open Admin Lab > Cognitive workspace, and click Update state. Use "Are you conscious?" in chat to verify the direct state report.

## What the reconstruction does

The replacement module derives operational metrics from existing SQLite counters and configured provider metadata, stores one active goal and up to 100 reviews, rotates eligible learning workers, evaluates measured counter changes, and respects workspace pause. It does not independently invoke inference, browse, execute code, change permissions, or remove authentication. It is not proof of consciousness, factual accuracy, fluency or model-weight learning. Existing learning workers retain their controls and budgets.

## Testing

All 175 included Python tests (including six metacognition tests) and all eight included simulated JavaScript tests passed using the available workspace dependencies. Python compilation and static JavaScript syntax passed. A separate local Uvicorn process using the cloud profile, isolated temporary database, dummy credentials, and disabled web/background research started and responded successfully for /healthz, authenticated cognitive refresh/status, and a direct consciousness query. SQLite persistence was checked. The Dockerfile's new import/database check was also exercised with the same isolated configuration.

The actual Render deployment, Docker image build, exact Render dependency versions, live provider calls, actual browser rendering, and GPU features have not been verified here.
