# Aiden Aether 4.21 — independent infrastructure
This is a migration release, not a claim that GitHub hosts an always-running GPU server. Aiden's existing provider-compatible routes remain available in compatibility mode. Independent mode blocks OpenRouter and Cloudflare inference, including fallback. Browser inference uses the device running the browser. Native inference uses the machine running Aiden's local engine. Open-weight model downloads and their terms still apply.

## Move the existing deployment to the no-third-party-AI test configuration
1. Export your private data under **Admin Lab → Export conversations, knowledge and images**. Keep this backup private and off GitHub. Free Render storage is ephemeral unless persistent storage has been configured.
2. Unzip the release. Upload the **contents** of the `aiden-nexora-main` folder into the existing source repository connected to Render (not the separate `aiden-ai-engine` Pages prototype). Replace the matching source files, including `nexora/`, `static/`, `tools/`, and `tests/`. Optionally add `.github/workflows/aiden-tests.yml` through GitHub's workflow file editor if the hidden folder is missed by uploads.
3. Commit and deploy the latest revision. Confirm `/healthz` reports `{"status":"ok","version":"4.21","profile":"cloud"}`. This verifies startup, not native model inference. Hard refresh the page; browser title and app header should both show 4.21.
4. With the existing password, open **Conversation → Use browser AI** and wait until it reads **Browser AI ready**. Do not download models to a work machine without permission. Test an introduction and an ordinary programming question. Browser AI is a small model and has limits; the previous browser-only mode does not gain server-side tools by itself.
5. When ready to disable third-party AI inference, edit these variables in Render Environment (keep existing password, profile and storage settings):
   - `AETHER_PROVIDER=browser`
   - `AETHER_AI_POLICY=independent`
   - `AETHER_IMAGE_PROVIDER=local`
   Keep the previous keys for rollback until verification, or remove them later. AETHER-prefixed settings take priority over older NEXORA settings. The pre-existing OPENROUTER_API_KEY and Cloudflare credentials are not used for their inference routes in independent mode.
6. Redeploy. Clear any incompatible saved AI execution-mode preference in **Settings → Connections → Configured defaults**. Open the Independent engine status panel, and check that policy is **independent**, chat provider **browser**, and external AI providers are blocked. Image provider may show **none** on Render, which is correct until your own image server exists. **Test my engine connection** is expected to report not configured if you haven't set up your own API.
7. Load browser AI again after a reload. Server-generated chat and AI images are intentionally unavailable without a running independent engine. Built-in deterministic tools can still work where supported; background cataloging, public-source research, and database features are separate from model inference. No automatic paid fallback. To return to the legacy provider temporarily, restore compatible policy and the previous provider/model/image settings, then redeploy.

## GitHub now
GitHub Pages serves static assets, not the FastAPI backend, a writable private database, continuous learning workers, or GPUs. The separate Pages browser prototype can continue to run on your device. The existing full app source remains in GitHub and its temporary backend remains on Render. The included optional GitHub Actions workflow runs the Python and browser-logic regression suites on commit/PR or manual dispatch. Standard hosted runners for public repositories are free subject to applicable GitHub terms; private repository usage is subject to your plan's allowance. Do not use Actions as a permanent inference host. Never commit passwords, engine keys, private databases, image libraries, local model caches, or backups.

## Later, launch the owner-operated engine on your own machine
The existing portable launcher can now start the authenticated native inference API. On Windows with Python 3.11 or 3.12 64-bit installed and the required GPU driver, open Command Prompt in the extracted project folder and run:
```bat
START_WINDOWS.bat --engine-api --full --yes --port 8080
```
Linux or macOS: run the corresponding launcher with the same arguments. Review model terms before using `--yes`. A first install downloads packages and weights; the full installation can require tens of GB. The launcher prepares one selected native Qwen model (1.5B by default or 0.5B) and optional local image models. It does not train a new foundation model. The API binds to loopback only. The generated secret is in `data/engine_api_key.txt` unless you specify an owner-controlled `AETHER_ENGINE_API_KEY` instead. Never upload it or share it in chat. Verify `http://127.0.0.1:8080/health` in your browser; this confirms the process, not model readiness.

Test the model list and a real completion from PowerShell in the project directory (use your own environment key if you supplied one):
```powershell
$key = (Get-Content .\data\engine_api_key.txt -Raw).Trim()
$headers = @{ Authorization = "Bearer $key" }
Invoke-RestMethod -Uri http://127.0.0.1:8080/v1/models -Headers $headers
$body = @{ model="aiden-local"; messages=@(@{ role="user"; content="Hello Aiden" }); stream=$false; max_tokens=80 } | ConvertTo-Json -Depth 5
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8080/v1/chat/completions -Headers $headers -ContentType "application/json" -Body $body
```
The included API is a limited OpenAI-compatible subset: authenticated model listing, non-streaming chat, and one 512x512 base64 image at a time using a cached SDXL Turbo or SDXL model. No unauthenticated inference, automatic download, arbitrary code execution endpoint, or automatic model/provider fallback. Real GPU performance and model compatibility must be tested on the target device.

To connect a separate Aiden web server to your own engine, configure:
```ini
AETHER_AI_POLICY=independent
AETHER_PROVIDER=independent
AETHER_ENGINE_URL=https://YOUR-SECURE-ENGINE-HOST/v1
AETHER_ENGINE_KEY=YOUR_PRIVATE_ENGINE_KEY
AETHER_ENGINE_MODEL=aiden-local
AETHER_IMAGE_PROVIDER=independent
AETHER_ENGINE_IMAGE_MODEL=turbo
```
The independent adapter also works with a compatible self-hosted chat server (configure its actual model ID); a chat-only server does not supply image generation. For both chat and image using our API, run the full installer and ensure the image model is cached and supported. Set `AETHER_AUTO_ASSESS=1` only if you want model-based background language assessment requests routed to your own engine; keep this off at first if the hardware is busy. The engine tests do not automatically enable the learning scheduler.

Do not set the Render engine URL to the laptop's `127.0.0.1`: it would refer to Render itself. A remote deployment needs an owner-controlled HTTPS ingress or private secure network that can reach the API; this is a separate setup step that requires an always-running inference host. Do not expose an unauthenticated port. The bundled API intentionally listens on loopback. Alternatively use the existing local-only web app on the laptop when home, without any remote ingress.

In the Aiden interface, open **Settings → Connections → Configured defaults** or select **My independent engine**. Save your mode and click **Test my engine connection**; a successful catalog test is not proof of chat or image generation. Ask a chat question; then switch out of browser mode to server AI and generate a test image only once configured. Generated images from the independent API are validated and saved in Aiden's private gallery; no Cloudflare image-generation request is required. The native model API itself also stores generated images on the host.

## What can be replaced
- Text model: browser now; independent native API or another owner-operated compatible server later.
- Image generator: the same local native diffusion stack exposed through an owner-operated API; not available on GitHub Pages or a free static host without browser-native image inference.
- Image hosting, knowledge and memory: Aiden's own authenticated gallery, SQLite data, local files, exports and backups. GitHub should hold the application, not the user's private data.
- Build validation: GitHub Actions regression workflow.
- Public live information: real public weather, map, research and market sources still need network access and, for optional providers, may need keys. The independent AI policy blocks external AI inference, not public data or initial model asset downloads.
- Existing controlled code proposal, testing, and rollback workflows remain in the project. Browser chat alone does not gain persistent code-writing powers, background learning, or server execution.
