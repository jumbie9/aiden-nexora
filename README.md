# Aiden Aether 4.24 — Cloud and Portable Edition

**New in 4.24:** [Vision Mini — original trained CPU image generation](VISION_MINI_4.24.md).

**Previous update 4.23:** [Browser programming and independent image controls](BROWSER_PROGRAMMING_4.23.md).

**Previous update 4.22:** [Browser workspace and independent GitHub Pages test edition](BROWSER_WORKSPACE_4.22.md).

**Browser image delivery repair:** [4.21.2 static asset fix](STATIC_IMAGE_REPAIR_4.21.2.md).

**Browser image repair:** [4.21.1 image routing and offline illustrations](BROWSER_IMAGES_4.21.1.md).

**New:** [Independent infrastructure and no-third-party-AI setup](INDEPENDENT_ENGINE_4.21.md).

**New in 4.18: Directed public-topic learning notebooks, source expansion, scheduled review, and local source-backed study reports for public subjects and languages. The previous language priorities, website studio, parallel learning, and metacognitive features are retained. See DIRECTED_STUDY_4.18.md.**

**Previous update 4.13: Skill-level language assessments, balanced coverage and adaptive review, with optional local-only FLORES+ evaluation import. Read LANGUAGE_COMPETENCY_4.13.md.**

**In 4.12: Automatic model proficiency diagnostics and opt-in local CUDA LoRA training with candidate regression gates and rollback. Read AUTOMATIC_MODEL_LEARNING_4.12.md.**

**In 4.11: Autonomous human-language and computer-language study, with a persistent curriculum and optional model sample tests. Read LANGUAGE_LEARNING_4.11.md.**

**In 4.10: Clickable image viewer and original PNG downloads. Read IMAGE_VIEWER_4.10.md.**

**In 4.9: Cloudflare Workers AI image generation from chat. Read CLOUDFLARE_IMAGE_SETUP_4.9.md.**

**In 4.8: Hybrid inference mode and single-prompt text/image/document workflows. Read HYBRID_WORKFLOWS_4.8.md first.**

**In 4.7: Natural-language image routing. Read IMAGE_CHAT_FIX_4.7.md first.**

**In 4.6: Cloud-compatible independent learning and restricted ranking-code evolution. Read SELF_LEARNING_AND_EVOLUTION_4.6.md first. Existing Settings and live-data instructions are in SETTINGS_AND_LIVE_DATA_4.5.md.**

**Testing on Render first? Follow CLOUD_STAGE_SETUP.md. The same source also runs natively at home.**

**Start with START_HERE.md and the START_WINDOWS.bat / START_MAC.command / START_LINUX.sh launchers.** This is the 4.24 native setup; Ollama and Render instructions below describe optional legacy paths.
An original, local-first Python personal intelligence system. Inspired by the idea of a fictional autonomous research assistant, not a recreation of Person of Interest or its proprietary assets.

## Autonomous learning and code evolution
See AUTONOMOUS_LEARNING.md. The new opt-in local scheduler generates, benchmark-tests, Docker-tests, deploys and rolls back a restricted ranking function. Rate sources in chat to supply relevance feedback.

## Creative Studio
Optional local-only, opt-in private artwork workspace with curated nonsexual presets. Read CREATIVE_STUDIO.md for activation, controls, privacy boundaries and limitations.

## Image Studio upgrade
See IMAGE_STUDIO_SETUP.md for full local image configuration, model manager, quality controls, offline mode, LoRA selection, GPU metrics, image editing and history.

## Start here
If upgrading an existing installation, read UPGRADE_AND_REBRAND.md first. The database migration preserves the old file.
Read COMPLETE_INSTALLATION_GUIDE.md for a complete step-by-step Windows installation, GPU setup, model downloads, diagnostics, startup, voice, research, backup and recovery. For a full installation, use install_complete.bat and start_machine.bat.
1. Extract this ZIP into a normal folder on your HP OMEN laptop, e.g. C:\AidenAether.
2. Read SETUP_WINDOWS.md. Install the free software prerequisites, then double-click install.bat. The core web app is Python (FastAPI); the browser uses HTML/CSS/JavaScript.
3. Double-click start.bat. Open http://127.0.0.1:8000 and use username admin and the printed password.
4. Ask a question. Enter sends; Shift+Enter inserts a line. Normal chat uses the AI model, memory and optionally relevant saved knowledge. Public research is automatic for recognized current questions by default; change this in Settings. Independent background learning is separate. Replies are spoken automatically; use Test voice or Replay last reply if your browser blocks audio.
5. For GPU image generation, install the optional dependencies and use start_with_images.bat. For ranking-code experiments, prepare Docker separately.

## What this release actually implements
- Local inference through Ollama by default, with optional OpenRouter cloud provider for online server testing.
- SQLite chat history, related conversation lookup, a deduplicated source library and activity trail. Runtime files are written to data/ (or NEXORA_DATA). No model-weight retraining occurs.
- Parallel research via two fixed public APIs, Wikipedia and arXiv, plus saved-library retrieval; timed background topic research with pause/resume. Source failures don't prevent inference if the model is working.
- Evidence provenance checking (trusted endpoint shape, nonempty records, URL deduplication). Retrieved records include source links and are given to the model with instructions to acknowledge uncertainty. This does NOT establish truth, independent corroboration, or paper peer review. Source results are snippets/abstracts only; models can miscite or hallucinate.
- Admin Lab: provider configuration display, history/knowledge counts, research topics, pause/resume, manual research, activity, SQLite backup download, controlled ranking-code review/test/apply/rollback.
- Automatic browser speech synthesis, preferring voices marked localService; other browser voices may use an online service; animated original face responds to speech start/end. This is not phoneme-perfect lip sync or microphone recognition.
- Local optional text-to-image worker using Diffusers with SDXL Turbo and SDXL Base (selectable resolution and settings). Model files and software download separately. It serializes image inference against Ollama requests and asks Ollama to unload weights after each chat.
- Scenario comparison with user-specified outcome values and probabilities, expected value and sensitivity to ±10 percentage points. It cannot predict future events.
- Code improvement limited to a one-return arithmetic Python retrieval-ranking function. AI proposal or manual candidate, restricted AST checks, deterministic math tests, Docker isolation, explicit approval, one-revision rollback. No arbitrary self-rewrites, no host command execution, no general-purpose coding agent.
- Authenticated browser app, loopback-only Windows start, no cross-origin API access, request-header check on state-changing endpoints. Not audited for production or multi-user use.

## Project map
main.py — authenticated web API / scheduler
nexora/config.py — environment settings and generated password
nexora/store.py — SQLite store, matching, backup
nexora/research.py — fixed source adapters and evidence checks
nexora/engine.py — model providers, retrieval and context
nexora/tuning.py — restricted ranking implementation
nexora/evolution.py — proposal, sandbox and rollback
nexora/scenario.py — expected value analysis
tools/generate_image.py — local GPU worker
nexora/image_studio.py — model cache, job manager, configuration and history
static/ — original responsive UI, face animation and speech
tests/ — automated regression tests
Dockerfile — optional cloud app deployment
install*.bat, start*.bat — Windows helpers

## Privacy and scope
Default research sends each chat query to public research APIs and fetches topics on a schedule while running. Do not enter passwords, personal records, or confidential work data with public research enabled. Pause in Admin Lab or set NEXORA_WEB=0 before starting for offline operation. Local inference and stored data remain on your machine unless you opt into a remote provider or cloud host. Data is not encrypted by this application; use Windows account security and disk encryption. Do not expose the laptop directly to the internet. This assistant does not monitor people, cameras, telecoms or private accounts.

Aiden Aether improves retrieval and grows its library, but it is not conscious, self-training, unrestricted autonomous superintelligence, or an accurate future predictor.

## New in 2.7
See AETHER_2.7_GUIDE.md for crawler controls, private portrait, lexicon, legacy settings and test limitations.

## New in 2.8
Direct live weather, 7-day forecast and regional weather map in chat and the Weather tab. See LIVE_WEATHER_SETUP.md.

## New in 2.9
Independent public topic discovery, prioritization, research and persistent investigation history. Enabled by default while internet access is on and research is not paused. See INDEPENDENT_LEARNING_SETUP.md.

## New in 3.0
Weather provider failover and diagnostics. US Census lookup and NOAA/NWS hourly/daily forecasts are backup pathways. See WEATHER_FAILOVER_FIX.md.

## New in 3.1
Natural conversation, explicit web-lookup routing, tone-aware reply guidance, continuity and critical-reasoning guidance. See CONVERSATION_MODE_GUIDE.md.

## New in 3.2
Typo-tolerant intent routing, fuzzy location matching with clarification, and speech-synchronized progressive chat text. See SPEECH_AND_TYPO_GUIDE.md.

## New in 3.3
Cloud image generation is an opt-in alternative to the local CUDA worker. See CLOUD_IMAGE_SETUP.md for Render configuration, provider charges and verification limits. All previous conversation, weather, learning and local image controls are retained.

## New in 3.4
Start with HOME_SERVER_SETUP.md for complete Windows self-hosting. The chat header contains only Chat and Admin Lab; the other tools are available inside the admin tool navigation. The authenticated /gallery site supports personal uploads and browsing all stored images, plus download links. The local launcher start_home.bat uses Ollama and the local image worker, not paid cloud inference. This is personal self-hosting rather than a general-purpose multi-user cloud PaaS.

## New in 4.6
Portable-drive process locks, model integrity manifests and diagnostics, verified non-destructive backup/restore, optional alternate local port and improved Windows error reporting. See START_HERE.md.

**4.17 requested-language study:** See [REQUESTED_LEARNING_4.17.md](REQUESTED_LEARNING_4.17.md) for chat-based priorities, Guyanese Creole recognition, and testing.

**4.18 directed public-topic study:** See [DIRECTED_STUDY_4.18.md](DIRECTED_STUDY_4.18.md) for the study notebook, review scheduling and provider-independent reports.

**4.18.1 website routing hotfix:** See [WEBSITE_ROUTING_4.18.1.md](WEBSITE_ROUTING_4.18.1.md) for the exact screenshot wording and local HTML preview test.

**4.19 Programming Lab:** See [PROGRAMMING_LAB_4.19.md](PROGRAMMING_LAB_4.19.md) for source proposals, file consent, Safe Python execution, local Docker and installation.

**4.20 learning-question fix:** See [LEARNING_QUESTIONS_4.19.1.md](LEARNING_QUESTIONS_4.19.1.md) for provider-independent learning-process, current status and memory reports.
