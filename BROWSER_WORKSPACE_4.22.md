# Aiden Aether 4.22 — browser workspace and static Pages edition

The authenticated Python/Render application and local install remain intact. This release adds browser-side tools, not new model weights or automatic training. It preserves browser illustrations, independent AI policy, parallel backend learning, private gallery, code lab and native server support.

## Main Aiden app
1. Back up private data via Admin Lab / Export if needed. Keep private data, credentials, API keys and model caches off GitHub.
2. Extract the complete 4.22 source ZIP. Upload the CONTENTS of the aiden-nexora-main folder to the existing repository connected to Render; preserve the folder layout (not the ZIP or an extra nested root). New static/browser_workspace.js and main.py must both be present.
3. Render > Manual Deploy > Deploy latest commit. Verify https://aiden-nexora.onrender.com/healthz reports version 4.22. Hard refresh. No environment changes are required. Keep AETHER_PROVIDER=browser, AETHER_AI_POLICY=independent and AETHER_IMAGE_PROVIDER=local if using the existing no-third-party-AI profile.
4. Conversation should show "Local websites ready" and "Local image tool ready". Local tools work before WebGPU chat loading when the configured provider is browser; otherwise select Use browser AI.

### Memory test
Enable **Use device memory** in Conversation. Confirm only on a device where you are permitted to store personal notes.
- "Remember my name is Rohan"
- "What is my name?"
- Refresh and ask again. Notes persist on this origin/browser profile unless storage is cleared or restricted.
- "Show my saved memories", "Remember my favorite language is Python", "Recall Python", "Forget my name". Use Clear device memory to delete all saved notes after confirmation. Disabling memory stops use but retains notes until cleared.

Notes are unencrypted; do not save secrets or confidential workplace data. They are separate from server conversation history. Relevant bounded notes go only to the local worker for ordinary browser chat. If you explicitly turn on server history, generated replies may mention notes. This is explicit device-note persistence, not a retrained network or synced general knowledge.

### Website test
- "Write a simple HTML Hello World website and display it here".
- "Create a modern portfolio website for Rohan".
- "Build a dark landing page for Aiden".

The output is a controlled static HTML/CSS template, with an isolated iframe preview, source display, copy and Download HTML. Generic sites include placeholders for user content. The composer is not an arbitrary custom code generator, cannot execute JavaScript, forms, backends or interactive app code, and does not publish websites. User titles are escaped. Generated pages contain a restrictive CSP, no scripts, and no remote assets. A dedicated exact CSS hash permits the controlled style. Files are not saved to server history; download to keep. Existing server Programming Lab remains available subject to host capabilities. Local illustrations remain simple procedural PNGs, not photorealistic diffusion; an owner's configured inference engine can provide genuine AI images.

## Separate GitHub Pages testing (optional)
The separately supplied browser-edition ZIP contains index.html at its root. Use it for the existing aiden-ai-engine prototype repository, NOT the main Render source repository.
1. Extract the standalone ZIP.
2. Upload the extracted files directly into the Pages prototype repository root, replacing the old index.html. Commit.
3. Under Settings > Pages, choose Deploy from a branch, main, / (root) if not set already. Wait for the deployment; visit its Pages URL.
4. Test website generation, images and memory before loading an AI model. These tools work without Render, OpenRouter or Cloudflare. Optional Load Browser AI downloads Qwen/WebLLM assets to the device and requires compatible WebGPU and permitted network/model downloads. The static edition does not include server login, history, gallery, crawling, server Programming Lab, or independent diffusion inference. Anyone with the Pages URL can load the static site; never enter confidential information on a shared/work device.
5. Device notes are origin-specific; Render and Pages have separate memory. The Pages build does not send notes to Render. If storage is blocked, local drawing and HTML still work.
6. For new builds, run python tools/build_pages.py /path/to/empty/output from the full source tree. The builder copies the same browser code, sets relative URLs, includes .nojekyll and needs no Node compilation or API keys.

## Verification and limits
244 Python tests (authenticated assets and Pages build) and 17 JS test scripts; compile and syntax checks. Actual local cloud-profile app /healthz 4.22, all 18 referenced assets HTTP 200. Executed delivered workspace and drawing code; verified note recall, Hello World HTML and exact CSS hash, actual Canvas PNG. UI tests used simulated DOM/storage. End-to-end browser rendering, real model inference with notes, live Render deployment and Pages publishing, and device GPU inference remain unverified. The template composer and device notes are not autonomous AI training.
