# Aiden Aether 4.20 — browser inference (experimental)
This release adds a separate, opt-in browser chat path to the existing Aiden application. It does not make GitHub Pages a remote inference server, nor does it replace the existing Render deployment. It is an alternative to OpenRouter **for text chat**, running a small open-weight Qwen 0.5B language model using WebLLM inside a dedicated browser worker.

## Deploy on Render
1. Back up your existing private knowledge via Admin Lab > Export. Keep that ZIP private; never commit it or your passwords.
2. Extract the release archive. Update the existing Aiden Aether source repository with the files **inside** `aiden-nexora-main/` (including new files under `static/` and `tests/`). Commit to the branch used by Render. Do not upload this ZIP to the separate aiden-ai-engine Pages repository.
3. Keep your existing Render environment, password and storage. Do not delete or replace configured keys just to test browser mode. Wait for `GET /healthz` to report version 4.20, then open Aiden and refresh.
4. In Conversation, select **Use browser AI**. Confirm the initial model download only if permitted on your computer. The chosen model may download several hundred MB or more. A startup generation test must pass before the model is ready.
5. Ask: "Explain how computers learn." Then: "My name is Rohan." and "What is my name?" The compact test model has short session context and may be inaccurate.
6. Optionally tick **Save browser replies to server history**. This sends your question and generated answer to your authenticated Aiden server for conversation storage; entries are explicitly labelled as browser-generated and unverified. It does not load the server knowledge database into the small model.
7. Select **Use server AI** to switch back, clearing the browser model/context. No automatic cloud fallback is performed. If browser inference fails, retry the model or switch explicitly.

## Scope and limits
- WebGPU and secure context required; workplace restrictions, available graphics memory, or CDN/model-download access may prevent loading. Do not bypass workplace restrictions. The worker chooses f16 when supported, otherwise f32, and uses a 1024-token context with 800-character input and 160-token output limits.
- Browser inference is a text-only chat option. It does not access tools, internet research, code execution, images, continuous background learning, or server-side generation jobs. These remain available under their existing server configuration. Standalone GitHub Pages remains a separate prototype.
- Audio uses an available local browser voice in browser mode; otherwise text is displayed.
- The model SDK is pinned to WebLLM 0.2.89 and public assets are downloaded in the worker. The main application keeps its same-origin CSP; the worker has a separate CSP that permits CDN/model asset downloads but excludes same-origin API connections. This limits access, not a formal security audit. Never enter credentials or confidential workplace data.
- Browser saving is optional and uses the current authenticated server database; cloud ephemeral storage can still be lost on restart. Replies are not verified evidence. No browser-to-server inference API is claimed.
- Tested in this development environment: 232 Python tests and 13 JavaScript test scripts, including mocked WebGPU/model startup and error recovery. Real external model downloading and GPU inference were not tested here.

## Rollback
Revert the 4.20 source commit on GitHub if needed. The added history-origin table does not delete prior conversation records.
