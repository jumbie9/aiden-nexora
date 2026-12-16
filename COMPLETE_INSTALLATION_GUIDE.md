# Aiden Nexora 2.6 — The Machine
## Complete Windows 11 installation and operating guide

This guide installs an original, local-first research assistant, with conversational AI, memory, public-source research, a voice-responsive face, standard Image Studio, private Creative Studio, Scenario Lab and Admin Lab. It is not the fictional Machine's original code, a self-training neural network, or an unrestricted surveillance system.

### 1. Before you begin
Use your own HP OMEN, not the work computer. The target configuration is Ryzen 9 8940HX, 32 GB RAM, GeForce RTX 5060 laptop GPU and 1 TB storage. No additional hardware is planned. Actual VRAM, driver compatibility, available disk space, Windows version and performance must be checked. Reserve at least 60 GB of free space for packages, models and images; 80–100 GB is a more comfortable planning allowance if you intend to cache both image models and Docker. These are estimates, not measured requirements. Plug the laptop in and use a reliable internet connection for setup. Allow substantial download time.

You will download:
- Python 3.12 x64 and its launcher (Python interpreter).
- Ollama for Windows, then Qwen 2.5 7B (local text model).
- NVIDIA GPU driver and CUDA-enabled PyTorch wheels (image compute).
- Optional SDXL Turbo and SDXL Base weights (image models).
- Optional Docker Desktop and WSL 2 (controlled code-improvement tests).

The ZIP contains the application source, scripts, documentation and tests, not third-party installers or multi-gigabyte model weights. Install from official providers only. The local software does not require OpenRouter or an image API subscription.

### 2. Extract the application
If updating the 2.4 installation, see UPGRADE_AND_REBRAND.md for safe migration and the new environment variable prefix.
1. Download the complete ZIP from ChatGPT to the laptop.
2. In File Explorer, right-click the ZIP > Extract All.
3. Choose a simple destination, e.g. C:\AidenNexora25. Locate the folder containing main.py, install_complete.bat, start_machine.bat, and README.md. Do not run scripts from inside the ZIP. If the extraction adds another nested Aiden_Nexora_2.6 folder, open that inner folder.
4. In Explorer select View > Show > File name extensions, so .bat files are visible.
5. To open Command Prompt in the application folder, click the Explorer address bar, type cmd, and press Enter. All commands in this guide use Command Prompt unless otherwise stated.
6. If upgrading a prior installation, shut it down using Ctrl+C in its server window. Copy the old data directory to a safe backup, then copy it into the new app folder (or point NEXORA_DATA to the intended existing data directory). Never overwrite your only backup. Do not copy the old .venv; recreate it using the installer.

### 3. Update Windows and NVIDIA graphics driver
1. Open Settings > Windows Update. Install applicable updates and restart.
2. Download the driver for your laptop GPU from https://www.nvidia.com/Download/index.aspx or HP's official support site. Choose GeForce RTX 5060 Laptop GPU and your Windows version. Follow the manufacturer installer and restart if prompted.
3. Open Command Prompt and run:

    nvidia-smi

Expected: a table showing the NVIDIA GPU name, driver version and total/used GPU memory. If this command fails, fix the driver before installing image-generation dependencies. The CUDA version shown is the driver's supported CUDA version, not proof that PyTorch CUDA is installed.

### 4. Install Python
1. Visit https://www.python.org/downloads/windows/ and choose a supported Python 3.12 x64 installer or the official installation manager that can install 3.12. The 3.12.10 release has a Windows x64 installer at https://www.python.org/downloads/release/python-31210/; use the latest appropriate security-maintained 3.12 installation available.
2. If using the traditional installer, select Add Python to PATH and ensure the Python launcher is included. Install.
3. Close and reopen Command Prompt, then type:

    py -3.12 --version

Expected: Python 3.12.x. If you have multiple Python versions, do not uninstall them; the provided scripts explicitly use 3.12.

### 5. Install Ollama and verify local text generation
1. Download Ollama from https://ollama.com/download/windows and run the installer.
2. Start Ollama from the Start menu if it is not already running in the system tray. It serves a local API at port 11434.
3. Close/reopen Command Prompt. Run:

    ollama --version
    curl.exe http://127.0.0.1:11434/api/tags

Expected: Ollama version and a JSON model list (it may initially be empty). If the API is unreachable, start Ollama. If the tray app is not running, you can run ollama serve in a separate terminal, leaving that terminal open; do not start a second server if one already owns port 11434.

4. The complete installer in the next step downloads qwen2.5:7b automatically. To download manually instead:

    ollama pull qwen2.5:7b
    ollama run qwen2.5:7b

Ask it "Explain how a solar panel works in one paragraph." If it responds, the independent text model works. Type /bye to exit. To verify the downloaded model later run ollama list. Older or slower systems can use qwen2.5:3b as described in troubleshooting.

### 6. Install Nexora and image dependencies together
1. Return to the application folder.
2. Double-click install_complete.bat.
3. The installer creates .venv with Python 3.12, installs FastAPI/Uvicorn/httpx, downloads the Qwen text model, then installs the CUDA 12.8 PyTorch wheel and Diffusers, Transformers, PEFT and related image packages.
4. Wait until the script reports success. The installer stops on a failed command rather than proceeding blindly. If the image dependency phase fails, the core installation may still work; investigate before repeating it.
5. Run check_installation.bat. Check that Python 3.12 is present, nvidia-smi lists your GPU, Ollama responds, the core imports report OK and CUDA available is True. The optional Docker section may fail until Docker is installed.
6. If the GPU test reports False, use the official PyTorch selector at https://pytorch.org/get-started/locally/ to obtain the appropriate Windows/pip/CUDA command, and run it using the virtual environment's Python executable. Do not install a CPU-only wheel if you intend to generate images locally.

Manual alternative, if the combined script fails:
    install.bat
    install_images.bat

For a targeted CUDA check in the application folder:
    .venv\Scripts\python.exe -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.version.cuda)"

If the correct CUDA wheel is installed, the second printed value should be True. A separate CUDA Toolkit installation is not part of the normal PyTorch wheel setup.

### 7. First boot and sign in
1. Leave Ollama running.
2. Double-click start_machine.bat. This forces the local Ollama provider, enables image jobs and makes Creative Studio available only on the local launcher. It uses the same server as start.bat.
3. The command window prints the username (admin), generated password and browser address. Save the password in a password manager. Do not share it.
4. Open Edge or Chrome on the laptop and visit http://127.0.0.1:8000.
5. Enter admin and the password from the terminal. The application is a browser UI served by your own machine, not the ChatGPT website.
6. The password is saved in data/password.txt by default so subsequent launches reuse it. The folder must be protected by Windows account access. If you set NEXORA_PASSWORD explicitly, it replaces the stored password for that launch and must be at least 12 characters.
7. Keep the server window open. Close it gracefully with Ctrl+C. Do not forward the port, expose it via a tunnel, or run on a public interface.

### 8. Test chat, memory and speaking face
1. In Chat, type "Hello, explain how artificial intelligence models work." Press Enter.
2. An answer should appear. Shift+Enter inserts a new line. The displayed provider should be ollama and model qwen2.5:7b.
3. Ask a follow-up, close/reopen the page and check that conversation history remains.
4. Speech is automatic. Send "Please introduce yourself in two sentences." The browser should play a locally installed voice, and the face should move while speaking.
5. If no local voice is found, use Windows Settings > Time & language > Speech to add a language voice, restart Edge/Chrome, and try again. Voice availability depends on browser support; the face is a speech-responsive animation, not a photorealistic phoneme generator. Stop voice cancels playback.
6. If chat fails, test Ollama independently with ollama run qwen2.5:7b and inspect the server window.

### 9. Set up public-source learning and the permanent library
1. Open Admin Lab. Confirm the provider, conversation count, knowledge records, and activity display.
2. Enter priority topics in Background topics, one per line (e.g. artificial intelligence, astronomy, renewable energy). Save topics.
3. Enter a public topic under Run a research cycle, then click Research now. Inspect source titles and activity.
4. The scheduler runs while the app remains open and the laptop is awake, at a default 15-minute interval. It queries fixed Wikipedia and arXiv endpoints. It is not a general unrestricted internet crawler.
5. Ask a related question in Chat. It searches saved library records and live sources concurrently when research is enabled. Source links and failures are shown below responses.
6. Pause research from Admin Lab whenever entering potentially confidential text. The default online mode sends the complete question to public research APIs. Cached library retrieval continues during pause. For offline use, follow section 13.
7. Source validation verifies source provenance, not factual truth. The knowledge library grows; no automatic model-weight retraining takes place.

### 10. Download and test the image models
1. Open Image Studio. Check that Local image engine enabled appears and GPU metrics display.
2. Under Model manager, read the publisher terms for SDXL Turbo and SDXL Base. Download SDXL Turbo first.
3. Model files may take many gigabytes and time to download. Keep the server running until Complete. The application may retain a Hugging Face cache plus a local saved model copy.
4. In Create image select SDXL Turbo, enter "A realistic oak tree in a misty forest at sunrise", keep width/height 512, steps 4 and guidance 0.
5. Click Generate locally. Wait for the job to complete. The Preview and Image history should show the image. Save downloads it.
6. When ready, download SDXL Base. Select it for negative prompts, seeds, 512/768/1024 pixel sizes, 25 steps and guidance 5 as starting settings. Begin at 512×512 and increase only after measuring VRAM and stability.
7. To generate from chat, select your model and click Use selected model in chat. In Chat type "Generate an image of a mountain lake" or click Generate image.
8. To edit existing images, click Edit in the regular image gallery, describe the intended changes, set strength (start at 0.65), then generate. The feature is image-to-image generation, not masked object editing.
9. For a compatible trusted SDXL LoRA, put its .safetensors file in data/loras, refresh Image Studio, choose SDXL Base and select the adapter/influence. Review its license. Adapter training is not included.

Model terms:
- https://huggingface.co/stabilityai/sdxl-turbo
- https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0

### 11. Creative Studio (private artistic workspace)
1. Start with start_machine.bat or start_with_creative_studio.bat, not the basic launcher.
2. In Admin Lab find Creative Studio. Confirm the 18+ statement and enable for 30 minutes. The age check is self-attestation, not identity verification.
3. In Image Studio scroll to Creative Studio. Choose a curated nonsexual artistic preset and model; seed is optional. Create private artwork.
4. Images are saved in data/private_art, independently of regular image history. Download via Save, delete via Delete, and select Lock when finished.
5. The mode automatically locks after 30 minutes and on restart. Private files are not encrypted; Windows account security remains necessary. It retains existing model protections and does not change the regular image model's capabilities.
6. Creative Studio is local-only, not enabled on the cloud test deployment.

### 12. Optional Docker sandbox for ranking improvements
Install this component if you want the controlled self-improvement feature. Core chat and images do not depend on Docker.
1. Check Task Manager > Performance > CPU for Virtualization enabled. If WSL 2 is unavailable, consult Microsoft/HP documentation rather than changing firmware blindly.
2. In an Administrator PowerShell window, install or update WSL if needed:
    wsl --install
    wsl --update
   Restart if Windows prompts you. See https://learn.microsoft.com/en-us/windows/wsl/install.
3. Download Docker Desktop x86-64 from https://docs.docker.com/desktop/setup/install/windows-install/. Use the WSL 2 backend and Linux containers. Review its license and system requirements.
4. Start Docker Desktop; wait until its engine is running. In Command Prompt:
    docker version
    docker run --rm hello-world
5. Double-click prepare_sandbox.bat. It pulls python:3.12-slim for the isolated ranking tests.
6. In Admin Lab, ask AI to propose a ranking formula or use the editable candidate. Save the candidate, click Sandbox test, then review the code and test output.
7. Only approve after a successful test and reviewing the change. A rollback restores one previous revision. No host commands or arbitrary self-rewrites are supported. Do not expose the Docker socket to public services.

### 13. Offline operation
First download Ollama model(s), image dependencies and desired image weights. Stop Nexora using Ctrl+C. Double-click start_machine_offline.bat. It sets NEXORA_WEB=0 and NEXORA_IMAGE_OFFLINE=1 and uses the local Ollama provider. This disables public research and new model retrieval. Ask a chat question and generate a cached-model image to test. You can disconnect Wi-Fi for a true offline acceptance test; installed local voice may still work if browser exposes it. Uncached models cannot generate in this mode. This does not disable all unrelated Windows background networking; use your OS/network settings for that.

### 14. Scenario Lab, daily operation and backups
- Scenario Lab compares options using probabilities and outcome values you supply. It calculates expected value and sensitivity, not real-world future prediction.
- To keep research active, keep your laptop plugged in, application running, and adjust Windows sleep settings as appropriate. Close the server with Ctrl+C before shutdown or upgrade.
- Use Admin Lab > Download database backup for the SQLite database. For a complete backup, stop the app, copy the entire data folder to a secure backup location, and separately preserve Ollama/Hugging Face cached weights if needed. The database download alone does not include images, password or ranking files.
- For a DB-only restore, stop the app, back up current files, replace data/nexora.sqlite3 with the wanted backup, and remove old SQLite WAL/SHM sidecars only after making that backup and ensuring the server is stopped. Restart and verify history.
- Keep the previous release folder until you verify the new installation. Do not delete old model caches until the new system works.

### 15. File and launcher map
| File | Purpose |
|---|---|
| install_complete.bat | Core packages, text model, GPU image dependencies |
| install.bat | Core app and Qwen model only |
| install_images.bat | Optional image dependencies only |
| start_machine.bat | Local text, images, online research by default, Creative Studio |
| start_machine_offline.bat | Local text and cached images, no public research |
| start.bat | Core app, loopback |
| start_with_images.bat | Core app + image jobs |
| start_with_creative_studio.bat | Creative Studio launcher |
| check_installation.bat | Python/Ollama/NVIDIA/CUDA/Docker checks |
| prepare_sandbox.bat | Pull Docker sandbox base |
| data/password.txt | Generated login password (secret) |
| data/nexora.sqlite3 | Conversation and knowledge database |
| data/images | Regular image files |
| data/private_art | Private creative files |
| data/image_models | Local image model copies |
| data/loras | Trusted local adapters |
| TEST_RESULTS.txt | Recorded automated verification |

### 16. Common problems
| Symptom | Check and remedy |
|---|---|
| py is not recognized | Install Python launcher, reopen CMD, run py -3.12 --version. |
| Ollama not recognized | Reopen CMD after installing Ollama, check ollama --version. |
| Connection refused on 11434 | Start Ollama from Start menu, or run ollama serve in a separate terminal if not already running. |
| Website won't open | Leave the server window open, inspect errors, visit the precise printed URL. |
| Port 8000 in use | Stop old instance, or set PORT=8001 in CMD then start_machine.bat. |
| Incorrect password | Read the printed password or data/password.txt; close/reopen browser if it cached old credentials. |
| Text inference too slow | ollama pull qwen2.5:3b, then set NEXORA_MODEL=qwen2.5:3b before start_machine.bat. The smaller model sacrifices quality. |
| CUDA False | Update GPU driver, install appropriate CUDA PyTorch wheel in .venv using official selector, rerun diagnostics. |
| GPU out of memory | Close GPU-heavy apps, use Turbo 512×512, avoid parallel workload. Image and chat requests share a GPU lock. |
| Model download incomplete | Check disk space, model terms/access, internet and offline toggle. Restart app. Move aside only confirmed incomplete cache folders after stopping server. |
| Creative Studio locked | Start with local machine launcher, sign in, enable in Admin Lab. It expires in 30 minutes. |
| No speech | Install local Windows speech voice, try Edge or Chrome, click Test voice or Replay last reply. |
| Knowledge remains empty | Check web switch, pause state, public API availability, and Admin Lab activity. Live source requests can fail or be rate-limited. |
| Sandbox test fails | Start Docker Desktop with Linux containers, pull python:3.12-slim via prepare_sandbox.bat. Review error. |
| Cloud deployment | See CLOUD_TESTING.md; GPU generation and Creative Studio are disabled by default on hosted server. |

### 17. Acceptance checklist
[ ] Python version 3.12 confirmed.
[ ] NVIDIA GPU visible; CUDA available True.
[ ] Ollama API responds; Qwen downloaded and responds in command line.
[ ] App opens at local URL and authenticates.
[ ] Chat answers, persists history and shows provider ollama.
[ ] Local voice and animated face respond (when supported).
[ ] Public-source research and knowledge records grow.
[ ] Turbo generates an image; gallery retains it after restart.
[ ] SDXL Base generation/editing works if selected.
[ ] Creative Studio unlocks, creates private image, locks and hides private gallery.
[ ] Offline mode answers and generates from cached model without internet.
[ ] Docker sandbox tests and rollback succeed if installed.
[ ] Database backup downloaded and full data backup made.

### 18. What was verified
The source and API routes were tested in a Linux/Python 3.12 environment with mock model workers; Windows installers and actual CUDA generation were not run on your HP OMEN. The first physical test is necessary. This release is a personal local app, not an independently audited production system, a continuously pretraining AI, or an exact reproduction of the fictional Machine.

Official references: Python https://www.python.org/downloads/windows/ ; Ollama https://ollama.com/download/windows and https://ollama.com/library/qwen2.5 ; PyTorch https://pytorch.org/get-started/locally/ ; Docker https://docs.docker.com/desktop/setup/install/windows-install/ ; WSL https://learn.microsoft.com/en-us/windows/wsl/install ; Diffusers https://huggingface.co/docs/diffusers/en/using-diffusers/sdxl_turbo .

## Autonomous enhancement setup (2.4)
Read AUTONOMOUS_LEARNING.md. After installing Docker Desktop and running prepare_sandbox.bat, use start_machine.bat, open Admin Lab > Autonomous improvement, enable automatic updates and click Run cycle now. Rate sources in chat to supply feedback. Updates are limited to retrieval-ranking Python code, validated, sandboxed and logged; security and core code do not change.
