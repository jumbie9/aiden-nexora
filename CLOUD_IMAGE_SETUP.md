# Aiden Aether 4.7 — Fix image generation on Render

**Why:** The original image engine is a local NVIDIA CUDA worker. A normal Render Docker web service has no configured CUDA worker. Do not enable the GPU worker on this cloud service simply to clear the message.

## Update your existing Render service
1. Back up your database and download any images you want to keep. Render's ephemeral disk can reset on redeploy.
2. Extract the version 4.7 ZIP. Replace the source files in the existing private GitHub repo with the contents of Aiden_Aether_4.7 (Dockerfile at repository root). Commit and push. Do not upload the PRIVATE_AVATAR_DO_NOT_UPLOAD folder, local data, .env, or credentials.
3. In Render, open the web service > Environment. Add/replace the following keys:
   - AETHER_IMAGE_PROVIDER = openrouter
   - AETHER_IMAGE_MODEL = bytedance-seed/seedream-4.5
   - AETHER_IMAGES = 0
   - AETHER_IMAGE_OFFLINE = 0
   - OPENROUTER_API_KEY = your existing secret key (leave it intact if already present).
   Preserve your existing chat provider and chat model. If legacy NEXORA_ variables are also present, the corresponding AETHER_ values take precedence. The model ID above is an example from OpenRouter's image API documentation; check live model availability and pricing before use.
4. Review the provider's current price, available credits, and key spending limit before enabling this option. See https://openrouter.ai/models and select an image-generation model supported by the Images API. Do not assume that openrouter/free includes image generation. No automatic credit purchase is configured by this application.
5. Save changes and deploy the latest commit. Wait for deployment to become Live, then refresh your browser. Verify the header shows 4.7.
6. Open Image Studio. Disable Offline image mode if it is enabled. The Cloud image generator should show the configured model and be active; local GPU controls remain disabled.
7. Return to Chat, type "Can you generate an image of a tre?", click Send or Generate image. Confirm the provider prompt and potential charges. The app submits one job and polls for the result. Image displays inline and is stored in the normal gallery. Do not repeatedly retry a timed-out request; check provider activity first.
8. If the provider rejects the request, read the displayed error. 401 means an invalid key, 402 means a credit or spending-limit issue, 404 suggests an unavailable model, and 429 means rate limiting. Review OpenRouter activity and model availability. The app does not automatically retry image-generation calls.

## Local laptop alternative
Keep cloud generation off (remove AETHER_IMAGE_PROVIDER or set it to local). On the HP OMEN, run install.bat, install_images.bat, and start_with_images.bat; see IMAGE_STUDIO_SETUP.md. Do not set AETHER_IMAGES=0 in your Windows environment if using the legacy NEXORA_IMAGES=1 startup script. Select SDXL Turbo to begin. GPU support and weights must be verified on the laptop. No external inference credits are needed for this local route.

## Privacy and limits
Cloud requests send the text prompt to OpenRouter and its model provider only after explicit confirmation. The personal avatar is not sent as part of a cloud image request. Private Studio is not connected to this provider. Provider terms and availability apply. Online image generation is unavailable when offline image mode is active. Cloud mode generates new images from text; local editing and LoRA controls still require the GPU worker. No paid provider requests, Render deployment or actual GPU synthesis were executed in our test environment.
