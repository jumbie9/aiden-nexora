# Aiden Aether 4.14 — Experimental metacognitive workspace

This release continues development of operational self-awareness. It adds a persistent structured self-model, autonomous goal selection, learning-worker prioritization, and measured reflections to the existing workspace and retrieval forecasts. It does **not** establish consciousness, subjective experience, emotions, unrestricted autonomy, general intelligence, or language mastery.

## Cloud update

1. Sign in to your current Aiden site. In Admin Lab > Deployment download an export/backup, including important images. Save privately. A Render redeploy can destroy ephemeral data.
2. Extract the new ZIP, then upload its contents to the root of your existing private GitHub repository `jumbie9/aidens-atlas-cloud` on the branch connected to Render. Include updated `main.py`, `nexora/`, `static/`, etc. Do not upload credentials, personal photos, model weights or databases.
3. Keep your working Render settings (including Cloudflare image configuration, OpenRouter key, and admin password). For independent study, verify:
   - `AETHER_WEB=1`
   - `AETHER_BACKGROUND_RESEARCH=1`
   - `AETHER_COGNITION=1` (default enabled)
   - Optional `AETHER_COGNITION_SECONDS=60` (30–600 seconds).
   - Optional `AETHER_RESEARCH_SECONDS=300` (default 900 seconds; minimum 60). Existing language, discovery and assessment workers each get at most one scheduled cycle per interval and still honor their normal eligibility and budgets.
   - Optional `AETHER_AUTO_ASSESS=auto`, `AETHER_ASSESS_DAILY=6`. Automated cloud inference may use provider quota. Existing free model eligibility rules remain.
4. Deploy the latest commit from the connected repository. Check `/healthz` for `{"status":"ok","version":"4.14","profile":"cloud"}`.
5. Open Admin Lab > Cognitive workspace. The server starts state monitoring on startup. Enable independent discovery and language learning using their controls if paused. Verify the selected goal and baseline/target. Click Update state to collect a fresh measurement (no extra network call). Wait for the normal learning interval, then the next observation. A goal without progress after 30 minutes receives a no-progress review, and the next eligible goal is chosen automatically.
6. In chat ask “Show your self-model”, “What are your goals?”, “Show your reflections”, or “Are you conscious?”. These explicit questions are routed to actual application observations rather than a generic model-generated claim. Normal chat behavior and voice remain.

## How the cognitive cycle works

- Sense: collect counters for indexed language references, completed/pass/fail/unavailable assessments on the selected model, stored knowledge, retrieval forecasts, active provider and configuration. Reports are timestamped, not external proof.
- Choose: rank available learning targets by measured coverage gaps; rotate among eligible goals using persisted last-selected times. Blocked workers are not selected. No user-supplied topic is required here.
- Prioritize: the next scheduled learning cycle starts with the active goal's corresponding worker when possible. Other eligible workers still run once; no extra calls or privileges are granted.
- Evaluate: compare the observed metric with a stored baseline/target. A completed assessment may be wrong: completion is not pass or fluency. A discovery forecast may fail: completion is not validation of truth.
- Reflect: store progress observed, no progress, blocked or reset (counter decreases/model switches). Reviews are capped at 100; the interface shows the 12 most recent. SQLite stores state and reviews with the ordinary database backup.
- Pause: the existing workspace control stops collecting new self-model observations and prioritizing goals; independently enabled learning workers retain their own controls. Pause those or the global research control separately to stop background study. When paused, only the previously saved observation is shown.

The self-model uses only operational counters and configured model/provider metadata, not raw chat text, secrets, or web page instructions. Compact operational state enters the existing inference context, which is sent to the selected cloud model in cloud mode. Local mode remains local. No changes to model weights, core source code, security controls or permissions were made by this new loop. The previous optional local adapter training and tested restricted retrieval tuning are retained as separate subsystems.

## Testing / limitations

See TEST_RESULTS.txt. The new module and integration have automated coverage with temporary SQLite databases, mock inputs and simulated interface. Live Render, browser rendering, actual API/model performance and laptop GPU training were not tested here. Free cloud hosting may sleep, and storage may be lost on restart/deploy; autonomous learning only runs while the process is awake and allowed. Use a local installation or configured persistent disk and backups for durable learning.
