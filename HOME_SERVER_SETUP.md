> Legacy 3.4 Ollama setup. For 4.0 native mode, follow START_HERE.md first. Only reuse the backup and private remote hosting portions of this guide.

# Aiden Aether 3.4 — Complete home installation

## What you are building
Your HP OMEN (Ryzen 9 8940HX, 32 GB RAM, RTX 5060, 1 TB SSD) runs a private Python web service, Ollama for local language inference, Diffusers/PyTorch for GPU image generation, and a private image hosting website. No additional computer or GPU is required for the intended personal workload. This replaces the need for Render and OpenRouter for your own personal app; it is not a multi-tenant PaaS for arbitrary users' applications. Windows, GPU and live remote access must be tested on your laptop.

Architecture:
- Browser -> Aiden web server (localhost port 8000) -> Ollama (localhost port 11434)
- Browser -> Image Studio/chat -> local CUDA image worker -> data/images -> private image library at /gallery
- Admin Lab -> host status (free storage, uptime, image count), research controls and tools.
- Optional Tailscale Serve -> private HTTPS access from authorized devices. Do not expose the current single-admin app on the public internet.
- Full text/image generation occurs locally when start_home.bat is used, but optional public web research and model downloads require internet.

No per-image or per-message API fee in local mode. Electricity, internet, finite disk/VRAM, model license terms and optional remote-access service plans still apply. Upload only images you are authorized to store. The image library is private: authenticated upload, view and save; no anonymous sharing or public accounts. Each upload is limited to 20 MiB, 16 megapixels, 8192 pixels per side; still PNG/JPEG/WebP are decoded and saved as PNG, stripping metadata. Keep original photos separately if you need exact originals/EXIF. There is no monthly image-count quota; storage is limited by your disk and generation by GPU/time. Do not rely on this single laptop as your only backup.

## Phase 1 — Prepare Windows
1. Plug in the laptop, install current Windows updates, and check that at least 100 GB is free (more for a growing library). Keep vents clear. On AC power set Settings > System > Power & battery > Screen and sleep so the computer does not sleep while you intend to host. The screen may turn off. Restore ordinary sleep settings when not needed.
2. Install the NVIDIA driver appropriate to your exact model from HP Support or https://www.nvidia.com/en-us/drivers/. Restart if requested.
3. Open Command Prompt and run `nvidia-smi`. Confirm RTX 5060 and available VRAM. If Windows doesn't see the GPU, fix the driver before installing images.
4. Download Python 3.12 x64 from https://www.python.org/downloads/windows/. Use the official signed installer, tick the PATH option and install the Python launcher. Open a new Command Prompt and run `py -3.12 --version`.
5. Download Ollama for Windows from https://ollama.com/download/windows, install and launch it. Open a new Command Prompt, run `ollama --version`, then `ollama pull qwen2.5:7b` and `ollama run qwen2.5:7b`. Ask a simple question then type /bye. The 7B model is approximately 4.7 GB in its default quantization. If it is too slow, use a smaller model (change AETHER_MODEL in start_home.bat to qwen2.5:3b after pulling it).
6. Optional: install Docker Desktop only if you want sandboxed ranking-code tests. Do not expose its daemon/socket to network users. Docker Desktop licensing/requirements depend on use; see SETUP_WINDOWS.md.

## Phase 2 — Install Aiden
1. Extract the Aiden Aether 3.4 ZIP. Move the inner application folder (Aiden_Aether_3.4) to C:\AidenAether. The file C:\AidenAether\main.py should exist. Keep the PRIVATE_AVATAR_DO_NOT_UPLOAD folder outside the application directory and private.
2. If migrating an old local app, stop that process, make a backup, and copy its data directory into the new app folder before starting. From Render, first download Admin Lab's SQLite backup; do not overwrite a live database. Copy your existing images individually if desired. Backup migration instructions for the exact database are in COMPLETE_INSTALLATION_GUIDE.md.
3. Double-click install_complete.bat. It creates a Python virtual environment, installs server dependencies including Pillow, pulls the chat model, and installs a CUDA-enabled PyTorch 2.9.1 wheel plus image dependencies. PyTorch 2.7 and later introduced Blackwell support; the installer uses the documented 2.9.1 CUDA 12.8 wheel. Use a current NVIDIA driver. Wait for completion.
4. Run check_installation.bat. Look for Core imports OK, CUDA available: True, and the GPU name. If CUDA is not available, use the official selector at https://pytorch.org/get-started/locally/ or previous-version page https://pytorch.org/get-started/previous-versions/ (choose Windows/Pip and a current CUDA build supporting Blackwell); do not install CPU-only Torch for image generation.
5. Double-click start_home.bat. It checks that Ollama is responding, sets Ollama/local image mode, listens only on 127.0.0.1, and prints the generated admin password. Keep this window open. The local script intentionally disables cloud image inference even if you used an OpenRouter key previously, and starts autonomous code updates disabled. No paid inference key is required.
6. Browse http://127.0.0.1:8000. Log in as admin using the printed password; the default password is stored in data/password.txt. Keep it private. If you set AETHER_PASSWORD or NEXORA_PASSWORD, use that password instead (minimum 12 characters).
7. Test chat, automatic speech and typo handling. Speech depends on your installed browser/system voices; the browser may use network voices, so choose local ones where available. If voice fails, Test voice or Replay last reply can initialize it.
8. On first access, click Admin Lab. Weather, Image Studio and Scenario lab appear inside the admin tool navigation only. Chat still accepts weather questions and image prompts. The image hosting link opens /gallery.

## Phase 3 — Download the image model and generate locally
1. With Aiden running, choose Admin Lab > Image Studio. Check GPU status.
2. Select SDXL Turbo. Review the official model page and license at https://huggingface.co/stabilityai/sdxl-turbo. Click Download next to the model. Internet is needed for this one-time download. Some models may require license acceptance or HF access credentials; use the official publisher's process.
3. Wait for model status Cached. Start at 512 × 512, 4 steps, guidance 0. Enter "A cinematic mountain lake and pine trees at sunrise." Generate locally. One GPU job at a time is supported.
4. Test from chat with "Generate an image of a tree." Once the image job finishes, the result appears inline and in the image library.
5. If memory is limited, close games/GPU-heavy apps, avoid simultaneous model downloads, stick to 512px and Turbo, and retry after freeing GPU memory. SDXL Base is optional for higher resolutions and editing; performance is not guaranteed.
6. When models are cached, use Image Studio's offline image setting to stop new model downloads. To also stop online learning/research set AETHER_WEB=0 by editing start_home.bat before the Python launch or pause research in Admin Lab. Weather requiring live data will fail offline. Cloud inference is already disabled by the home launcher.

## Phase 4 — Your private image hosting site
1. While the server is running, visit http://127.0.0.1:8000/gallery or use Admin Lab > Image hosting.
2. Sign in with the same admin account. Select one or several files and click Upload selected images. Files are processed one by one; errors appear per file. All normalized images are saved in data/images with unique IDs.
3. View or download any image. Previous/Next browse the full gallery, not just the newest image history. Generated images and uploaded files share the same storage. They remain available after restart.
4. A saved image URL can be opened from your authenticated private network. It is not a public image URL.
5. To free disk, stop the app, back up data/images, and remove only clearly identified unwanted PNGs and matching JSON sidecars. Do not delete unrelated folders. No automatic deletion occurs.
6. The library is a simple personal image-hosting service; it is not equivalent to a commercial public multi-user image host.

## Phase 5 — Make the laptop your personal Render-style host
Your app is already served by Uvicorn on Windows. Keep source in C:\AidenAether and data in C:\AidenAether\data. Admin Lab reports storage, uptime and image count. The Windows terminal shows live app logs. No Render subscription is necessary. There is no multi-tenant build/deployment platform; use the following repeatable local deployment process for your own service:
- Stop the app with Ctrl+C, copy the entire data folder to a backup location, then replace only source files from the newer package. Preserve the data folder and password.
- Run the installer again when dependencies change, restart start_home.bat, and test /healthz, chat and gallery.
- Restore the prior source and verified data backup if an update fails.
- If you want automatic start after Windows sign-in: open Task Scheduler > Create Task; name "Aiden Aether Home"; select Run only when user is logged on; Triggers > New > At log on; Actions > New > Program/script C:\Windows\System32\cmd.exe, Arguments /c ""C:\AidenAether\start_home.bat"", Start in C:\AidenAether. Under Settings configure "Do not start a new instance" and remove any unwanted time limit. Test by clicking Run after making sure no existing instance is running. Ollama must be configured to start at login; if it isn't ready yet, launch it first and restart the task. Use Task Scheduler to stop/start; do not run multiple servers at the same port. This is a personal login-time setup, not a Windows service with a production SLA.
- For another static personal site, create a separate project folder and test with `py -3.12 -m http.server 8080 --bind 127.0.0.1` from that folder. Keep files private; this is a development server, not a production public host. For arbitrary apps, use separate ports and their own process supervisors. Do not expose arbitrary code upload/execution to outsiders.

## Phase 6 — Optional private access from your phone or another computer
Recommended: Tailscale private networking, not public router port forwarding. Check plan eligibility and your employer's policies. Tailscale may require installing a client on each accessing device.
1. Install https://tailscale.com/download on the HP OMEN and your authorized phone or personal computer. Sign both into your private tailnet. Enable MFA; review access rules.
2. With the app listening only on 127.0.0.1:8000, open Command Prompt and run:
   `tailscale serve --bg http://127.0.0.1:8000`
3. Follow the prompt to enable HTTPS certificates if required. Run `tailscale serve status`. Open the HTTPS URL printed by the command on a connected authorized device; add /gallery to reach your image hosting site. Continue using Aiden's admin login as well.
4. Disable access with `tailscale serve reset` (this resets Serve settings on the device). Do not use Funnel, public NAT rules, or expose ports 8000/11434. Public hosting would require a separate hardened authentication system, TLS, isolation, quotas, abuse prevention and monitoring.
5. If your work computer does not permit client installation, use your authorized phone instead or get IT approval. This package deliberately does not bypass your workplace policies.

## Phase 7 — Backups, monitoring, and verification
- Backup the entire data directory after stopping Aiden, including knowledge DB, images, password and model cache if space allows. The SQLite-only backup button doesn't include image files. Keep a second copy on an existing authorized drive or trusted backup location. Never upload your son's avatar or password to GitHub.
- If you want your son's avatar, open Admin Lab > Personal avatar and choose the private PNG. This avatar is browser-local; set it separately on each device. Never send the personal avatar to an external generation service.
- Run check_installation.bat if the app doesn't start; check port 8000 is unused, Ollama is running, and Python dependencies installed. Use the terminal error to diagnose.
- Background learning runs only while the app is up, internet is enabled and learning is not paused. Its stored research is not proof of truth or neural weight retraining. Controlled code improvement modifies a bounded retrieval formula; it does not rewrite the entire core or become conscious.
- Tests: 84 Python tests (including authenticated gallery upload and cloud/local routing); existing three simulated browser tests. Actual Windows installation, CUDA model generation, remote access setup and browser visuals have not been tested on your hardware. Confirm each phase before enabling automatic start. No model weights bundled.

Official references:
- https://www.python.org/downloads/windows/
- https://ollama.com/download/windows and https://ollama.com/library/qwen2.5
- https://pytorch.org/get-started/previous-versions/
- https://pytorch.org/blog/pytorch-2-7/
- https://huggingface.co/stabilityai/sdxl-turbo
- https://tailscale.com/docs/reference/tailscale-cli/serve
- https://tailscale.com/docs/features/tailscale-serve
- https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/schtasks-create
