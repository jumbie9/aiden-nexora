# Aiden Aether 4.24 — cloud testing now, self-hosting later

**New in 4.24:** [Vision Mini — original trained CPU image generation](VISION_MINI_4.24.md).

**Previous update 4.23:** [Browser programming and independent image controls](BROWSER_PROGRAMMING_4.23.md).

**Previous update 4.22:** [Browser workspace and independent GitHub Pages test edition](BROWSER_WORKSPACE_4.22.md).

**Browser image delivery repair:** [4.21.2 static asset fix](STATIC_IMAGE_REPAIR_4.21.2.md).

**Browser image repair:** [4.21.1 image routing and offline illustrations](BROWSER_IMAGES_4.21.1.md).

**New:** [Independent infrastructure and browser-only setup](INDEPENDENT_ENGINE_4.21.md). The older OpenRouter configuration below remains optional compatibility mode.

This release has one Python source tree and two deployment profiles. Render provides a temporary browser-accessible test server; OpenRouter performs chat inference remotely. The home launchers use local model weights and native inference without requiring Ollama or OpenRouter. Local models, runtime packages and GPU drivers are not included in this ZIP; the native installer downloads supported packages and model weights on first use. OS-specific native binaries cannot be identical on Windows, Mac and Linux.

Existing Aiden deployment: follow DIRECTED_STUDY_4.18.md; preserve working image settings. If upgrading from before 4.16, include the earlier website studio and startup/parallel-learning changes too.

## 1. Keep your current test data
Before changing GitHub, open your current Render site, sign in as admin and download the database backup from Admin Lab. Download images separately if needed. Save these files privately. Do not commit passwords, API keys, backups, data directories, your son's photo or the PRIVATE_AVATAR_DO_NOT_UPLOAD folder.

## 2. Update GitHub
1. Extract the ZIP. Use the extracted directory containing Dockerfile and main.py.
2. Use your existing repository (jumbie9/aidens-atlas-cloud), preferably private.
3. Replace the old source with **all contents** of the extracted source directory, including Dockerfile, requirements.txt, main.py, portable_ops.py, nexora/, static/, tools/, and hidden ignore files. Do not create an extra nested directory. Remove stale source files only after a backup. Do not upload the separate private avatar directory.
4. Commit to the branch connected to Render. Do not include secrets or test data.

## 3. Configure Render (existing service)
Open Dashboard > existing Aiden service > Environment. Keep the existing OpenRouter key and set these variables:
| Variable | Value |
|---|---|
| AETHER_PROFILE | cloud |
| AETHER_PROVIDER | openrouter |
| AETHER_MODEL | openrouter/free (or your previously working model ID) |
| AETHER_PASSWORD | your existing unique 12+ character admin password |
| OPENROUTER_API_KEY | your own existing key, secret |
| AETHER_WEB | 1 |
| AETHER_BACKGROUND_RESEARCH | 1 for autonomous learning (0 to disable) |
| AETHER_IMAGES | 0 |
| AETHER_IMAGE_PROVIDER | preserve your working value (e.g. cloudflare) |
| AETHER_IMAGE_OFFLINE | 0 |
| AETHER_STORAGE_MODE | ephemeral |

AETHER_ variables override equivalent NEXORA_ legacy variables. Remove conflicting old settings when possible. Do not set PORT yourself unless needed; Render supplies the port. Set runtime Docker, repository branch main (or your branch), root directory blank for source at root, health check path /healthz. Save and manually deploy the latest commit. If cache causes a mismatch use Clear build cache & deploy. Docker installer includes Pillow. Wait for the service to report Live. Visit https://YOUR-SERVICE.onrender.com/healthz; expected status ok, version 4.24, profile cloud. This verifies server startup only, not remote inference.

For a new service instead, choose Web Service with Docker or optionally use render.yaml as a Blueprint (creates a separate test service). The blueprint requests the free plan; no disk or paid service is requested. Enter secrets in Render, never GitHub.

## 4. Test in order
- Open the normal Render URL. Username admin; password AETHER_PASSWORD.
- Type hello. Expect natural greeting, not unrelated Wikipedia results. Allow browser audio by pressing Test voice if needed.
- Ask a substantive question (model availability and quotas depend on OpenRouter). Verify natural chat, memory by asking a follow-up, and automatic spoken response with progressive text. Browser voice availability varies.
- Explicitly request web research; then try weather in Salisbury, NC. Weather uses dedicated external services, rather than Wikipedia.
- Open Admin Lab > Image hosting. Upload a non-sensitive small image and open it in the gallery.
- Open Admin Lab > Deployment. Verify cloud, temporary storage, and provider configuration. Export conversations, knowledge and images. Save the ZIP locally, never publicly.
- Optional: enable background research by setting AETHER_BACKGROUND_RESEARCH=1 and redeploying after exporting. Enable discovery in Admin Lab. Discovery picks topics autonomously and stores evidence; it is not neural weight training or consciousness. The free host can sleep or restart; it will not learn 24/7 reliably. Do not keep sending requests solely to defeat host idle limits.
- Local image workers are intentionally unavailable on typical CPU-only cloud instances. Optional OpenRouter images: select an exact supported image model ID, set AETHER_IMAGE_PROVIDER=openrouter and AETHER_IMAGE_MODEL, then redeploy. Each generation requires confirmation and may cost credits. See CLOUD_IMAGE_SETUP.md. Upload/gallery works without image generation credits.
- Code proposals can be reviewed in cloud. Running generated code, applying changes or rollback is restricted to the local profile.

## 5. Cloud limitations and data
Render free web services can spin down, restart, and lose local files on redeploy or other instance changes. Export before leaving, changing environment variables or deploying. Persistent disk service is a separately configured paid option; only set AETHER_STORAGE_MODE=persistent after provisioning and mounting it at /data. Changing this label alone does not make files persistent. OpenRouter sends your conversation context to a third-party service and may charge; consult your account limits. Do not upload private personal data to the test service. The avatar picker stores the photo in the browser only. Use HTTPS and a strong unique password; this single-user test application is not a hardened public multi-tenant hosting platform.

Official references:
- https://render.com/docs/free
- https://render.com/docs/disks
- https://render.com/docs/blueprint-spec
- https://openrouter.ai/docs

## 6. Move to your HP OMEN when ready
Export from Admin Lab > Deployment. The ZIP includes a manifest of SHA-256 checksums, database and ordinary gallery PNGs/metadata, not model weights, passwords, API keys, or the private studio. Maximum 256 MiB / 2048 gallery files. For larger data download the SQLite-only backup and separate images.
Follow START_HERE.md. Extract on your external SSD. With Aiden stopped, run:
Windows: START_WINDOWS.bat --restore "C:\Downloads\aiden-aether-data.zip" --restore-to "E:\AidenRestoredData"
Mac/Linux: ./START_MAC.command or ./START_LINUX.sh with --restore "/path/aiden-aether-data.zip" --restore-to "/path/AidenRestoredData"
Restore into a new directory (not existing data). Copy verified contents into a clean application data folder after preserving any prior data. Do not overwrite model caches or your only database. Run the appropriate launcher normally; choose native model and optional image setup. Expect initial downloads. Aiden generates a new local password if none exists. The web UI is available at http://127.0.0.1:8000 by default.
The portable drive carries source, weights and data; first use on another OS may require a separate native environment and packages. NVIDIA GPU drivers, Apple Metal support and host permissions depend on the computer. Home public access requires additional authentication, HTTPS and networking configuration; keep loopback by default.

**4.17 requested-language study:** See [REQUESTED_LEARNING_4.17.md](REQUESTED_LEARNING_4.17.md) for chat-based priorities, Guyanese Creole recognition, and testing.

**4.18 directed public-topic study:** See [DIRECTED_STUDY_4.18.md](DIRECTED_STUDY_4.18.md) for the study notebook, review scheduling and provider-independent reports.

**4.18.1 website routing hotfix:** See [WEBSITE_ROUTING_4.18.1.md](WEBSITE_ROUTING_4.18.1.md) for the exact screenshot wording and local HTML preview test.

**4.19 Programming Lab:** See [PROGRAMMING_LAB_4.19.md](PROGRAMMING_LAB_4.19.md) for source proposals, file consent, Safe Python execution, local Docker and installation.

**4.20 learning-question fix:** See [LEARNING_QUESTIONS_4.19.1.md](LEARNING_QUESTIONS_4.19.1.md) for provider-independent learning-process, current status and memory reports.
