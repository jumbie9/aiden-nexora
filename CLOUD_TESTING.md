# Browser-only cloud test — Render
The hosted app can test the interface, memory, knowledge and scenario logic without installing software on your work computer. A hosted app does not run on your laptop. Cloud inference sends questions and retrieved context to the configured model provider. Provider usage may cost money; set spending limits.

1. Extract the ZIP on a computer where extraction is permitted. Create a private GitHub repository and upload the contents of the Aiden_Aether_3.3 directory (Dockerfile must be at repository root). Do not upload data/, .venv/ or credentials.
2. In Render dashboard create a Web Service, connect the private repo and select Docker runtime. See https://render.com/docs/web-services. The Dockerfile listens on 0.0.0.0 and respects PORT. Choose a plan available to you; free availability/quotas may change. No GPU is assumed.
3. Add environment variables in Render:
   NEXORA_PASSWORD = long random unique password, at least 12 characters
   NEXORA_PROVIDER = openrouter
   NEXORA_MODEL = an exact currently available model ID from https://openrouter.ai/models
   OPENROUTER_API_KEY = your secret provider key
   NEXORA_WEB = 1 (or 0 for privacy)
   NEXORA_IMAGES = 0
4. Deploy; open HTTPS URL, login admin. Health check path /healthz. Verify inference, research, Admin Lab and scenario analysis. Use test data only.
5. Render's default filesystem is ephemeral. Download database backups before restart/redeploy, or use a supported paid persistent disk mounted at /data; verify its permissions. See https://render.com/docs/disks. A sleeping service will not research in background.
6. Cloud Docker sandbox is disabled in practice because no Docker daemon/socket is installed in the web service. Do not expose a Docker socket. Local Windows is the intended code-sandbox and GPU image test environment.
7. Stop or delete unwanted services and revoke test keys once finished.

If deployment fails: examine Render logs; check model ID and provider key; confirm Dockerfile root and port configuration. Health endpoint only proves HTTP process availability, not provider health.

## Sources for setup
- Ollama: https://ollama.com/download/windows and https://docs.ollama.com/api/chat
- PyTorch CUDA installer: https://pytorch.org/get-started/locally/
- Diffusers SDXL Turbo: https://huggingface.co/docs/diffusers/en/using-diffusers/sdxl_turbo
- Render web services/disks: https://render.com/docs/web-services and https://render.com/docs/disks

## Updating an existing Render deployment from 2.6
1. Download the database backup from Admin Lab before deployment (ephemeral disks may be reset).
2. Extract version 2.7 and replace the existing repository source files with the files in the Aiden_Aether_2.7 folder. Preserve the root layout and your existing Render Environment values. Do not upload your local data directory or API key.
3. Commit and push to the connected branch. In Render select Manual Deploy > Deploy latest commit if auto-deploy is disabled.
4. Refresh the deployed site when the build is live. Confirm the header displays 2.7.
5. Send hello. A greeting is served locally without the AI provider or public research. Then ask a substantive question such as Explain gravity in two sentences to test the real OpenRouter model.
6. Chat speaks replies automatically if browser speech works. Test voice and Replay last reply provide user-gesture playback. Stop voice interrupts the current reply. Local voices are preferred. Browser-default voices can use online services; avoid sensitive material.
7. Research has an eight-second collection deadline; completed sources and cached knowledge remain usable. OpenRouter has a 45-second request deadline, with explicit safe errors for invalid credentials, limits, unavailable models and connectivity. The browser also has a chat deadline. The exact real-world speed depends on the provider and service. A failed request is not retried automatically.

For the current 3.3 upgrade and optional cloud image provider, use CLOUD_IMAGE_SETUP.md instead of the historical 2.6 upgrade steps above.
