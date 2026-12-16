> For the complete installation sequence, read COMPLETE_INSTALLATION_GUIDE.md first.

# Windows 11 setup — HP OMEN
Target: Ryzen 9 8940HX, 32 GB RAM, RTX 5060 laptop GPU, 1 TB storage. No extra hardware is assumed. Your exact available VRAM and free disk space have not been verified.

## Phase 1: core
- Plug in the laptop. Install the latest NVIDIA driver for your laptop using NVIDIA or HP's official site. Verify in Command Prompt: nvidia-smi
- Install Python 3.12 x64 from https://www.python.org/downloads/windows/ (include launcher). Verify: py -3.12 --version
- Install Ollama from https://ollama.com/download/windows. Start Ollama; verify: ollama --version
- Extract the ZIP. Run install.bat. It creates a private Python virtual environment, installs FastAPI/Uvicorn/httpx and downloads qwen2.5:7b using Ollama.
- Run start.bat. Login at http://127.0.0.1:8000 with admin and printed password.
- Send "Explain how a neural network learns." The first request may take longer. Inspect Admin Lab and source links.
- For less VRAM pressure run ollama pull qwen2.5:3b, then in Command Prompt from this folder:
  set NEXORA_MODEL=qwen2.5:3b
  start.bat
- Run only one app process. Stop with Ctrl+C in its terminal. The scheduler only runs while the app is running and the machine is awake.

## Phase 2: locally generated images
For Aiden Nexora 2.6, follow IMAGE_STUDIO_SETUP.md for the expanded model manager and Image Studio controls.
1. Read SDXL Turbo terms at https://huggingface.co/stabilityai/sdxl-turbo and check intended-use restrictions. Allow several GB for model weights, caches and PyTorch (reserve at least 30 GB of free space for all components as a planning buffer).
2. Run install_images.bat. It tries CUDA 12.8 PyTorch wheels, which are suitable candidates for recent NVIDIA GPUs, then optional Diffusers dependencies. If that fails, use the current selector at https://pytorch.org/get-started/locally/ to select compatible Windows/Pip/CUDA packages and install into .venv. Check: .venv\Scripts\python.exe -c "import torch;print(torch.cuda.is_available(),torch.version.cuda)"
3. Stop the core server. Run start_with_images.bat. In chat, type "Generate an image of a tree in a misty forest" or enter a prompt and click Generate image. First run downloads model weights. Ensure model access and license compliance. Local generation itself does not send the prompt to a cloud service.
4. After a successful download, you can set NEXORA_IMAGE_OFFLINE=1 before start_with_images.bat to disallow further model retrieval.
5. If you experience out-of-memory errors, stop other GPU apps and check nvidia-smi. The worker uses CPU offload and 512×512 output; performance and hardware compatibility still need local validation. Do not assume that the GPU can run larger models and image generation concurrently.

## Phase 3: voice
Voice replies are automatic. A local browser voice is preferred. Use Windows Settings > Time & language > Speech to install a voice if necessary. If a local voice is unavailable, the browser default may use an online speech service. Use Test voice and Replay last reply to troubleshoot browser playback. Voice availability varies by browser. Stop voice interrupts playback.

## Phase 4: code sandbox (optional)
Install Docker Desktop (Linux containers) at https://docs.docker.com/desktop/setup/install/windows-install/ and start it. Docker Desktop's license depends on use. WSL2/virtualization may be required. Run prepare_sandbox.bat to pull python:3.12-slim. In the Admin Lab:
1. Ask AI to propose a ranking formula, or edit the candidate yourself.
2. Save the candidate, then test. The container has no networking, read-only filesystem and restricted CPU/RAM/process count. It mounts only the temporary candidate/test folder. A successful result does not prove model relevance.
3. Review source, then approve explicitly. Rollback restores one previous formula. The candidate is deliberately constrained to math expressions; no general source editing is supported.
4. Never mount a Docker socket into a hosted app. If Docker is absent, testing fails closed and approval remains disabled.

## Backups and recovery
Download SQLite backup in Admin Lab. To restore, stop the app completely, keep a copy of the entire data folder, remove old nexora.sqlite3-wal and nexora.sqlite3-shm if present, then copy the desired backup as data/nexora.sqlite3. Start again. This database backup does not include generated images, password or ranking files. Copy the whole data folder when stopped for complete app-state backups. Model files live separately in Ollama/Hugging Face caches.

## Settings (Command Prompt, before start.bat)
set NEXORA_WEB=0                  (private/offline mode, no public research)
set NEXORA_RESEARCH_SECONDS=900   (background interval; minimum 60)
set NEXORA_MODEL=qwen2.5:7b
set NEXORA_DATA=C:\AidenNexoraData
set NEXORA_PASSWORD=your-long-random-private-password
set PORT=8001
Configuration requires restart. The generated password is in data/password.txt unless overridden. Protect it.
