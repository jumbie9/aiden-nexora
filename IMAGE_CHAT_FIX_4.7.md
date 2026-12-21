# Aiden Aether 4.7 — image requests in natural conversation

## Symptom and fix

"can you generate an image of a tre" used to reach the normal text model because the frontend only matched commands beginning with generate/create/draw/make. The text model could then say it could not create images.

The authenticated chat endpoint now detects explicit image intent before text inference. It extracts the prompt (in this example "a tree"), checks server-side local/cloud image configuration, and returns a typed image request. The frontend confirms cloud costs if necessary, submits one job, polls it, speaks a completion message, and shows the real returned image. The Generate image button uses the same preparation endpoint. Ordinary text requests, including technical questions about image generation, continue through chat. This is conservative heuristic parsing, not universal typo correction or general natural language tool execution.

No provider calls happen during intent detection. If no image engine is configured, Aiden explains setup instead of claiming to have generated an image. Cloud calls require explicit confirmation, may consume credits, and are not automatically retried. The app stores completed images in the gallery; it does not add image attachments to the persistent chat transcript.

## Deploy on Render

1. Export your previous data in Settings > Learning & memory. Extract the ZIP at your computer and replace the root source files in the GitHub repo linked to Render. Keep private data and keys out of Git.
2. On Render > Environment verify AETHER_IMAGE_PROVIDER=openrouter, AETHER_IMAGE_MODEL (a valid image model such as bytedance-seed/seedream-4.5), AETHER_IMAGE_OFFLINE=0, AETHER_IMAGES=0, and existing OPENROUTER_API_KEY. Keep all previous research, evolution, password and chat variables. The image model is separate from the chat model. Verify provider prices and credit balance. See https://openrouter.ai/bytedance-seed/seedream-4.5 and https://openrouter.ai/collections/image-models for current availability. The normal Render cloud profile cannot use the laptop's local CUDA worker.
3. Deploy latest commit. Check /healthz for version 4.7. Reload the site. If Image Studio's persisted Offline image mode remains checked, uncheck it there. The Connections settings section reports configured image backend.
4. Ask "can you generate an image of a tre" and press Send. Check the confirmation, confirm if you accept the possible charges, and wait for image completion. Try "Could you create a picture of a sunset?" and "Draw me a dragon". Ask "How do image generators work?" to verify it remains a text question.
5. If you get a provider error, read it and check OpenRouter account activity before retrying. A configured provider doesn't guarantee credit, model availability or generation success.

## On your HP OMEN

Retain the existing portable setup and image installation scripts; use your local image worker and model files through the image-enabled launcher. On a local installation with local image generation enabled, the request does not go to OpenRouter. This release does not change model filters or image provider policies.

## Tests

See TEST_RESULTS.txt. Mock provider tests return an actual small PNG fixture; that is not a generative-model test. No paid requests, Render deployment, or physical GPU inference was performed.
