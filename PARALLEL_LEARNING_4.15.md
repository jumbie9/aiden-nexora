# Aiden Aether 4.15 — parallel learning

## What changed

Previously Aiden scheduled one language reference, then public discovery, then one model diagnostic, sequentially. The independent learning scheduler now starts three separately paced lanes: language-reference batches, public-topic discovery, and selected-model diagnostics. Existing crawler, workspace, restricted ranking improvement and opt-in local adapter-training workers retain their own schedules and safeguards. A slow model check does not hold up the next reference or discovery lane.

The full catalog stays in SQLite. A batch chooses **up to eight distinct due targets** by default, alternating human languages and computer languages/notations whenever both have eligible work (normally four of each). When one category has no due targets, the other can fill the unused places. Unattempted targets take precedence over ordinary retries/refreshes, with periodic attention to a measured weak sample. A batch does not repeat its language IDs. New batches work through the rest of the catalog rather than waiting to master one language before beginning another.

Default cloud retrieval concurrency is two; default local retrieval concurrency is four. The selected references are fetched concurrently within that bound and saved by one coordinator. An already indexed reference is retained if a refresh fails. Retry scheduling, workspace telemetry, durable counters/backup format, existing authentication and inference selection are preserved. The single monitored goal is a measurement target, not an exclusive study assignment.

Public Wikipedia requests across lanes share a four-request in-process cap and a cooldown on rate-limit/unavailable/maxlag responses. The language batch stops launching additional fetches after a rate-limit signal and preserves its own cooldown in SQLite. Started requests may finish during a pause or shutdown; cancelled work is not committed by the language coordinator. No new provider credentials or paid inference are required. Existing diagnostic checks still honor their daily budget; optional starter benchmarking is limited to one invocation per batch. Local neural training remains opt-in, curated, budgeted, and protected by the existing GPU lock. Online references do not automatically become training labels.

## Update an already working 4.14 Render service

Export a backup of your existing application data before a redeploy whenever possible. Render ephemeral storage can be reset. Extract this ZIP.

Upload these complete **seven runtime files** into the corresponding folders on the branch connected to Render. The previous 4.14 missing-module and chat-routing repairs are already in this package:

- Repository root: main.py
- nexora/: config.py, languages.py, metacognition.py, research.py
- static/: index.html, languages_ui.js

Keep your existing Dockerfile, API keys, admin password, image settings, web/background permissions, and storage settings. No schema migration is required. Commit and deploy the latest version. The rest of the ZIP is a complete tested source distribution for fresh/local installs. Follow START_HERE.md for native installation; bootstrap.py has the current release label. Older version-specific guides are historical.

Expected health response: {"status":"ok","version":"4.15","profile":"cloud"}.

## Settings (defaults work without editing your environment)

The following optional Render environment variables also work with local portable launchers via environment configuration:

- AETHER_LANGUAGE_BATCH=8: distinct catalog targets selected per round (supported range 1–24).
- AETHER_LANGUAGE_PARALLEL=2: concurrent language fetch workers on cloud (1–4, additionally limited by batch size; local default 4).
- AETHER_RESEARCH_SECONDS: existing time between completed rounds in each lane (default 900 seconds; minimum 60). Keep your existing value. For example, 300 means a five-minute wait between rounds.
- AETHER_BACKGROUND_RESEARCH=1 and AETHER_WEB=1: required for scheduled reference and public discovery work. Preserve your configured pause controls.
- AETHER_AUTO_ASSESS=auto and AETHER_ASSESS_DAILY=6: existing eligibility and budget; do not increase paid/provider inference without intending to use it.
- AETHER_LANGUAGE_BENCHMARK=0: recommended; the separate optional starter benchmark is off by default.

If you need more throughput after observing defaults, try 12 targets and 3 concurrent fetch workers. Increase only if the service and public sources remain responsive; all eight/thousands of targets are **not** simultaneous network/model calls. The shared Wikimedia cap and rate-limit cooldown can reduce concurrency. More targets per round means more source requests, not necessarily more successful indexed references. Free hosting may sleep; background workers run only while the server is awake and permitted.

## Verify in Admin Lab

1. Confirm health and login, then open Parallel language learning.
2. If study is paused, choose Resume study. Click Study next batch when no batch is active and no source cooldown is in effect.
3. Observe selected targets, currently fetching names, recent batch attempted/indexed/retry counts, and independent discovery/diagnostic status.
4. Ask "What languages do you know?" and "What have you learned independently?" to see the batch configuration and real stored reference/diagnostic results.
5. Confirm pauses, no unexpected web use in ordinary chat, and export a backup.

## Testing and limitations

188 Python tests passed (179 existing plus nine new targeted tests), nine simulated JavaScript tests passed, Python compilation and JS static syntax passed. Controlled mocks proved actual overlap via barriers, mixed selection, persistent indexing, new-target rotation, no duplicate batch, pause, source rate-limit cooldown, shared Wikimedia cooldown, bounded settings, optional benchmark call cap, authenticated manual batch routing, and concurrent lane starts. A real local Uvicorn process using cloud profile, a temporary database, dummy credentials, disabled web/background research and no OpenRouter key successfully ran /healthz and authenticated language/previous metacognition routes. No live Wikimedia/Render/OpenRouter or laptop GPU tests were performed. This validates concurrency and indexing mechanics, not fluency, universal knowledge, consciousness, live provider availability, or model-weight retraining on Render.
