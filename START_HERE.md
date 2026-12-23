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

**Testing on Render first? Follow CLOUD_STAGE_SETUP.md. The same source also runs natively at home.**

## Start here: one download, one guided launcher
Extract this entire ZIP to a writable folder on your SSD, external SSD or USB drive. Open the extracted source folder containing main.py and the launchers. Do not run inside the ZIP. One launcher automatically configures native Python packages, model weights, local web hosting and your data folder. No Ollama server, Render, OpenRouter, paid API key, Docker container or virtual machine is required for ordinary operation.

Important distinction: this is portable source and data, not a universal executable binary. Windows, macOS and Linux use different native dependency formats and GPU drivers. The first time you run on a new host or from a changed drive location, the installer may build a new native Python dependency directory. It uses the host Python interpreter, not a VM. A compatible 64-bit host Python 3.11/3.12 and permission to run programs are prerequisites. There is no promise of compatibility with every computer, including old Intel Macs or restricted work machines. PyTorch/other native binary wheel availability determines exact supported configurations.

## New in 4.8 — hybrid inference and single-prompt workflows

Read HYBRID_WORKFLOWS_4.8.md for cloud and home setup.

## In 4.7 — conversational image requests

Read IMAGE_CHAT_FIX_4.7.md for the fix and Render image engine setup.

## In 4.6 — independent learning and code evolution

See SELF_LEARNING_AND_EVOLUTION_4.6.md for the cloud and home activation steps.

## Drive safety, diagnostics, verified backups

### Upgrade from 4.0 without losing your data
1. Stop Aiden, finish active image/model jobs, and back up the old data directory.
2. Extract this ZIP into a new folder on your external drive.
3. Copy the old application's `data` directory to the new application folder. Do not copy the old `.runtimes` directory; native dependency environments are host/path-specific. If disk space is limited, after obtaining a separate verified backup you may move the data instead of making a second copy. Do not erase the old source/data until tests pass.
4. Launch the correct START_ script. It may reinstall native dependencies; existing valid model weights are reused.
5. Stop the old version before launching the new one. The new launcher and server coordinate advisory file locks to block double-launches and maintenance while a 4.6 session is active. This cannot protect against programs bypassing the launcher or an unplugged drive. Keep the drive connected until the server has fully stopped.

### Read-only model diagnostics (no dependency or model downloads)
Run the following with Aiden stopped. Windows examples:
    START_WINDOWS.bat --doctor
    START_WINDOWS.bat --verify-models
    START_WINDOWS.bat --test-model

On macOS or Linux substitute `sh START_MAC.command` or `sh START_LINUX.sh`.
The first command reports OS, Python, disk capacity, native package location, model file readiness and GPU availability; it also reports missing runtime packages. The second hashes model files that have integrity manifests. The third attempts one real local text inference using already installed weights; it prints timing and output or fails clearly. These checks do not install models or charge an API. Newly downloaded chat/speech models have SHA-256 manifests; legacy models can be checked for file presence, but a prior hash baseline does not exist. The manifests detect subsequent corruption, not publisher authenticity. Image-model status checks cache metadata only; image generation is the real functional test. Models missing required files are redownloaded during ordinary installation. For a deep hash mismatch, stop Aiden, move the affected model folder aside, then run the installer; do not delete your only copy until the replacement works.

### Private backup and non-destructive restoration
Stop Aiden first. From Windows Command Prompt in the app folder:
    START_WINDOWS.bat --backup "F:\AidenBackups\aiden-data.zip"
The command streams an archive of the database, settings, stored images, credentials and other user data. It excludes model/download caches by default. Use `--include-models` to include the model files (but not the Hugging Face download cache):
    START_WINDOWS.bat --backup "F:\AidenBackups\aiden-full.zip" --include-models
Use the corresponding shell launcher on Mac or Linux, with a path appropriate to your OS. Choose a destination outside the Aiden data folder. The backup file must not already exist. Backups are **not encrypted** and contain private information and the login password; store them securely, ideally on a different device.

Restore into a new folder, never over live/old data:
    START_WINDOWS.bat --restore "F:\AidenBackups\aiden-data.zip" --restore-to "F:\AidenRestoredData"
The restore checks archive entries, file lengths, paths and SHA-256 hashes. It rejects traversal, duplicate/conflicting names, and corruption. It will not overwrite an existing folder. Once validated, with Aiden stopped, preserve your existing data folder as a separate backup, then copy the restored folder contents into a new application data folder. If you used a backup without models, preserve/copy the model directories separately or re-run the installer to download models. Don't manually alter memory databases. No public web endpoint performs backup extraction.

### Other launch improvements
- `--port 8080`: choose a different local port if 8000 is occupied (for this launch).
- `--no-browser`: start the server without opening the browser automatically.
- 4.6 Admin Lab shows the local model catalog and the status of downloaded chat models. Change the selected model through the same launcher with `--model qwen-0.5b` or `--model qwen-1.5b`, after stopping Aiden.
- Use `--offline` on a prepared host; no model downloads or public research will run.
- Windows launcher now propagates installer failures instead of masking them with the pause command.

## Step 1: Prepare the drive
- An external SSD is preferable for model loading. Keep at least 60–100 GB free for the initial full install, models, caches, and library growth. Multiple operating-system dependency caches use additional space. Model downloads can take a long time.
- To share one drive among Windows/macOS/Linux, use a filesystem each host can read and write (often exFAT). Before formatting **back up every file**: formatting erases files. You do not need to format if your existing filesystem works.
- Some removable filesystems do not support native executable environments, permissions or symlinks reliably. Use the `--host-cache` option below on such systems; app source, model weights, memories and images still stay on the external drive, but native dependencies go into your host's user cache instead. Keep the drive physically secure; if feasible use a compatible encrypted volume. SQLite and file writes are not designed for pulling a drive out while the server is running.
- On Windows install Python 3.12 x64 from https://www.python.org/downloads/windows/ if not installed, including the launcher. NVIDIA users install a current driver. On Apple Silicon install Python 3.12 from https://www.python.org/downloads/macos/ if required. Linux users need host Python 3.11 or 3.12 and its venv/pip packages. On supported Debian/Ubuntu versions, install python3.12-venv if your configured Python is 3.12, or the matching 3.11 package. Use your distro package manager; do not replace system Python.
- Run on computers you own or have permission to use. An external drive is not a means to bypass workplace software restrictions.

## Step 2: Extract and start the app
Example locations:
- Windows: E:\Aiden_Aether_4.6
- Mac: /Volumes/AidenDrive/Aiden_Aether_4.6
- Linux: your mounted drive/Aiden_Aether_4.6

Double-click START_WINDOWS.bat on Windows.
For macOS, open Terminal, cd to the application folder and run:
    sh START_MAC.command
For Linux, open a terminal, cd to the application folder and run:
    sh START_LINUX.sh
These scripts all call bootstrap.py. You can alternatively enter:
    python3.12 bootstrap.py
or on Windows:
    py -3.12 bootstrap.py

On the first launch, the installer shows model license locations. Read them and confirm the installation. Downloads and package setup take place automatically. This includes:
1. Isolated native Python dependency directory for this machine.
2. PyTorch (CUDA wheel selected for detected NVIDIA Windows/Linux x64; normal CPU/MPS build elsewhere), Transformers and web dependencies.
3. Official Qwen2.5 1.5B Instruct safetensors model.
4. Official Whisper Tiny speech-to-text model.
5. Diffusers and official SDXL Turbo image model.
6. Aiden web server and private image hosting.
7. Persistent database, password, model cache and media directories.

The packages and weights are downloaded over the internet; they are not bundled in this small source ZIP. No paid API is contacted. Software/model license terms apply, and some model publishers may require account/access approval. Review the license links before accepting. If a download fails, the installer reports an error rather than pretending it has installed. Rerunning can continue a partial model download. Do not run older legacy Ollama installers unless you specifically want Ollama.

When ready, the launcher prints the admin password and starts the browser at http://127.0.0.1:8000. Username: admin. Password is generated at first run and stored in data/password.txt. Keep it private. The interface runs only on localhost by default. No router port forwards.

## Step 3: Use all major features
- Chat: send a normal question (for a real inference check, ask "Explain how gravity works in two sentences", not a simple hello which the conversational layer handles locally).
- Voice: click Record voice, allow browser microphone access, speak up to 29 seconds, then Stop recording. Whisper processes audio on the server CPU. Review the transcribed text and press Send. The audio upload is only to your own localhost server. Browser speech synthesis uses installed local voices in native mode; if none exists, it displays text rather than sending text to an online voice. Reply text reveals with speech word/chunk events as supported. Mic requires localhost/HTTPS and permission; not every browser has required audio APIs.
- Images: ask "Generate an image of a tree". Use Admin Lab > Image Studio for model presets and gallery. Turbo starts at 512x512, 4 steps. Supported CUDA GPU is recommended. Apple Metal/MPS is attempted when available; it is not tested on your Mac and SDXL may exceed memory. CPU image generation is disabled unless explicitly enabled by the owner (it can be extremely slow and memory-heavy).
- Image hosting: http://127.0.0.1:8000/gallery. Upload selected still PNG/JPEG/WebP up to 20 MiB each; authenticated gallery lists all uploaded/generated images. Uploads are normalized to PNG and metadata removed; keep originals separately. No public uploads/share links. Capacity limited by disk. No per-image charge.
- Weather: ask for city/state weather while online. Weather, map data and explicit web research use external public services; no paid inference API. Weather/online map won't work in offline mode.
- Independent learning: Admin Lab controls ongoing topic discovery and optional public crawler. Subject discovery and saved evidence do not retrain the neural model. Crawler respects robots/access controls and limits. It does not search private sites or collect passwords.
- Reasoning: native instruction model plus conversation/retrieval, scenario comparison, and persistent memory. A 1.5B model's reasoning quality is not equivalent to a large commercial AI.
- Code improvement: controlled changes to retrieval ranking formula only. It requires a separately installed Docker engine to run the isolated tests, and explicit startup opt-in (`--allow-improvement`) plus Admin Lab activation. Passed candidates can be deployed within that bounded module with rollback. No unrestricted self-modification, consciousness, feelings, or autonomous neural retraining is claimed. Docker is NOT installed by the portable installer and is not needed for ordinary chat or images.
- Personal avatar: use Admin Lab > Personal avatar to select the separately packaged private picture. Browser-local storage means set on each browser yourself. Do not upload the private avatar folder or data directory to GitHub.

## Step 4: Move the drive to your next computer
1. Stop the server by Ctrl+C in its terminal. Wait for any image jobs, model downloads or transfers to finish. Close browser tabs; stop background tasks.
2. Use OS safe eject, unplug and connect to the next authorized computer.
3. Check host Python and GPU driver availability. Run the correct launcher again.
4. The same source folder and data folder are used. New native dependency setup may need internet on the first use of that computer, CPU architecture, Python version or drive path. Previously downloaded model files are reused.
5. Once the native packages and model weights are ready on a given host, run the launcher with `--offline` to disable internet research and cloud inference and avoid downloading models. No VM/container is created for inference.

Portable directory structure:
    Aiden_Aether_4.6/
        START_WINDOWS.bat
        START_MAC.command
        START_LINUX.sh
        bootstrap.py
        main.py
        .runtimes/             native dependency caches, per OS/host/path
        .package-cache/        reusable package downloads
        data/
            native_models/     shared Qwen, Whisper, optional GGUF
            image_models/      shared SDXL model weights
            hf_cache/
            images/            generated and uploaded images
            password.txt
            portable_settings.json
            ...               memory database, research, ranking, logs

Never delete or overwrite your only data folder. Back up data when the server is stopped. Treat the removable drive as a single-writer database; do not run from it on two computers at the same time. If you already used 3.4 locally, stop it and copy its data folder into 4.0 after making a backup. If using Render, download the database backup and images separately; restore only while the server is stopped.

## Options (all three launchers accept these)
Use the normal launcher without arguments for subsequent runs.

- `--chat-only`: install chat/web/gallery only, skip Whisper and image package/model downloads.
- `--full`: upgrade from chat-only to full setup.
- `--model qwen-0.5b`: smaller chat model for lower-RAM CPU computers.
- `--model qwen-1.5b`: default portable model.
- `--device cpu`: force chat to CPU when GPU memory/driver is inadequate.
- `--device auto`: detect CUDA/MPS or CPU.
- `--host-cache`: store native dependency directories in the current user's host cache; shared models/data stay on the drive.
- `--repair`: reinstall native dependencies if import checks fail. If model files are corrupt, stop app and move the affected model folder aside before repair/download; keep other data.
- `--no-run`: install without starting the server.
- `--offline`: require already-installed local files, disable research/inference network access.
- `--cpu-images`: explicitly allow CPU rendering. Requires adequate RAM and time.
- `--allow-improvement`: allow opt-in bounded code improvement after Docker setup. It is not necessary for research and remains user-controlled in Admin Lab.
- `--backend gguf`: optional direct llama.cpp Python bindings. Place a compatible trusted GGUF model at data/native_models/custom.gguf beforehand. The installer attempts to install llama-cpp-python (a native build may require CMake, a C/C++ compiler, or compatible wheel). Default CPU mode; advanced owners can configure native accelerated builds. The standard PyTorch backend is recommended if those dependencies are unavailable. This optional path has not been executed in a real native environment.
- `--backend transformers`: return to the supported default route.
- `--yes`: acknowledge the initial download prompt only after you reviewed licenses.
Options such as device, model, host-cache and full/chat-only are saved in data/portable_settings.json; offline is per launch. To revert an optional persistent switch like cpu_images/allow_improvement/host_cache, close Aiden and edit that JSON boolean to false.

Windows example for lighter CPUs:
    START_WINDOWS.bat --chat-only --model qwen-0.5b --device cpu
Mac with a non-executable removable filesystem:
    sh START_MAC.command --host-cache
Linux offline after a completed installation:
    sh START_LINUX.sh --offline

## Private access and home hosting
The home server and gallery replace the personal Render use case. They are not a public multi-tenant hosting platform. For optional access from your phone or another authorized computer, use Tailscale Serve (separate optional native software/account; verify employer policies). Keep Aiden and Ollama (if using legacy mode) unexposed. Enable HTTPS certificates in your tailnet and run:
    tailscale serve --bg http://127.0.0.1:8000
Open the private HTTPS URL shown by tailscale serve status, plus /gallery for image library. No public Funnel or router forwarding. To disable access run tailscale serve reset. See https://tailscale.com/docs/reference/tailscale-cli/serve. Earlier HOME_SERVER_SETUP.md describes Windows scheduling and backup; its Ollama setup is legacy and should be skipped for 4.0.

## What runs on each operating system
- Windows x64 + modern NVIDIA RTX: target HP OMEN; CUDA 12.8-compatible PyTorch 2.9.1 wheel selected if nvidia-smi is detected. Verify driver. If not detected, CPU package used; reinstall with --repair after fixing driver.
- Linux x64: native CPU or compatible NVIDIA CUDA wheel; Python venv, compatible glibc and drivers required. ARM64 Linux depends on supported available native wheels.
- macOS Apple Silicon: host ARM64 Python and PyTorch MPS where available, otherwise CPU. Use CPU for stability when MPS is incompatible. SDXL may be impractical on lower-memory machines.
- Intel Mac, Windows ARM, older OS/CPU, unsupported GPU, low RAM: not verified and may fail to install a compatible wheel. There is no universal binary covering all devices. CPU chat on a compatible machine can use the smaller default option.
- GPU acceleration varies; exact benchmarks and memory usage unverified. Default model chosen for portability and reasonable RAM use, not highest reasoning quality. Native subprocess loads model per request to release memory between workloads, so model loading adds latency.

## Testing and limits
95 Python automated tests passed (including mocked native worker routing, timeout/consent/auth, upload gallery, device selection, path and offline safeguards), plus the existing three simulated browser checks. Source files compile and JS parses. A live Linux localhost HTTP smoke test also passed for startup, authenticated status, greeting, gallery and microphone script serving without weights. This environment has no torch, transformers or GPU; actual model inference, speech recognition, Windows/macOS/Linux installer downloads, CUDA/MPS rendering, remote access and GUI rendering have NOT been live-tested. The package is a working implementation with those verification steps pending, not a certified production installer.

Official references:
- https://docs.python.org/3/library/venv.html (native Python dependency paths are host-specific)
- https://pytorch.org/get-started/previous-versions/ (2.9.1 CPU/CUDA build)
- https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct
- https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct
- https://huggingface.co/openai/whisper-tiny
- https://huggingface.co/stabilityai/sdxl-turbo
- https://huggingface.co/docs/transformers/chat_templating
- https://github.com/abetlen/llama-cpp-python

**4.17 requested-language study:** See [REQUESTED_LEARNING_4.17.md](REQUESTED_LEARNING_4.17.md) for chat-based priorities, Guyanese Creole recognition, and testing.

**4.18 directed public-topic study:** See [DIRECTED_STUDY_4.18.md](DIRECTED_STUDY_4.18.md) for the study notebook, review scheduling and provider-independent reports.

**4.18.1 website routing hotfix:** See [WEBSITE_ROUTING_4.18.1.md](WEBSITE_ROUTING_4.18.1.md) for the exact screenshot wording and local HTML preview test.

**4.19 Programming Lab:** See [PROGRAMMING_LAB_4.19.md](PROGRAMMING_LAB_4.19.md) for source proposals, file consent, Safe Python execution, local Docker and installation.

**4.20 learning-question fix:** See [LEARNING_QUESTIONS_4.19.1.md](LEARNING_QUESTIONS_4.19.1.md) for provider-independent learning-process, current status and memory reports.
