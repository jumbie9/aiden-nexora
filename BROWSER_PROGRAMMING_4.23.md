# Aiden Aether 4.23 — browser programming and independent image controls

## Test at work with GitHub Pages

Upload the **contents** of the separately supplied GitHub Pages ZIP to the root of your existing aiden-ai-engine repository, replacing existing filenames. Keep `index.html` spelled exactly once, not index.html.html. Commit, wait for the Pages deployment, and open the existing Pages URL. Refresh (Ctrl+F5). The heading should say 4.23 · Browser edition.

- Start with Compact (Qwen 2.5 0.5B). Click Load browser AI; the initial public model download can be large. Wait for the startup inference test to pass. WebGPU is required. Only use a workplace computer if your IT policy permits local inference and the downloads.
- For a larger model, Stop browser AI, choose Balanced (Qwen 2.5 1.5B), then Load browser AI. This requires more memory/download time; the actual browser SDK catalog and shader support are checked before loading. If unavailable, choose Compact. No hidden model or server fallback.
- Try “Write a Python program that adds two numbers”, “Write a JavaScript function that sorts an array”, or “Create an interactive website calculator”. The local model receives a dedicated code-generation prompt, separate from chat and device memory. A complete fenced draft is displayed with copy and download actions. A missing/incomplete code block is reported, not replaced with an invented source file.
- Small models can make mistakes or truncate code. JSON drafts also receive a basic parse check. Other languages are **not executed or independently checked**. Review every draft before running, especially on a workplace device. Model-drafted HTML is source only: no model code runs in the conversation. The existing trusted local template composer still produces a rendered Hello World/static website with a sandboxed preview.
- “Generate an image of a tree” uses the existing local procedural illustration tool. This is not diffusion or photorealistic generation. Optional neural text inference uses downloaded pretrained weights; it is not training the model on your device notes. No cloud inference API or key is needed for these browser features, although GitHub Pages, SDK and model-weight hosting are external infrastructure.

## Upgrade the full Render deployment

Extract the full source ZIP. Upload the contents of aiden-nexora-main to your existing full backend repository (not the standalone Pages repository). Preserve private environment variables and the existing data volume. Commit and deploy. Check /healthz; version should be 4.23. The page title and all JS asset cache suffixes also use 4.23. Use existing independent configuration from CLOUD_STAGE_SETUP.md / INDEPENDENT_ENGINE_4.21.md. Browser model source drafts are local; they are not sent into server chat history. Compact or Balanced ordinary replies may be saved with the existing opt-in checkbox.

## Real image generation on your own hardware (not GitHub Pages)

The authenticated Aiden Engine API previously only accepted 512x512. It now supports the existing local SDXL Base worker with optional size, steps, guidance, seed and negative text. Turbo has the same 512x512 and model-specific restrictions as before. The API checks all options before calling the cached GPU worker; no automatic downloads or outside inference fallback.

After installing and caching the SDXL Base model on the home GPU host, choose independent provider in the full deployment. The optional owner-configured defaults on the **calling Aiden server** are:

```ini
AETHER_IMAGE_PROVIDER=independent
AETHER_ENGINE_IMAGE_MODEL=sdxl
AETHER_ENGINE_IMAGE_SIZE=768x768
AETHER_ENGINE_IMAGE_STEPS=25
AETHER_ENGINE_IMAGE_GUIDANCE=5
# Optional repeatable seed:
AETHER_ENGINE_IMAGE_SEED=12345
```

Retain your trusted AETHER_ENGINE_URL and AETHER_ENGINE_KEY privately. Do not put them in GitHub, the standalone page, or browser source. The engine host must run local/native mode with images enabled; see INDEPENDENT_ENGINE_4.21.md. Use the connection test in Settings to check whether the selected image model is listed. A catalog check does not prove image generation works. Generate a small test image before larger ones. The independent API defaults remain turbo, 512x512 if you do not change the environment. SDXL size is limited to multiples of 64 from 512 to 1024 per dimension. Turbo supports at most 8 steps, guidance 0, and no negative prompt.

The API accepts authenticated POST /v1/images/generations with e.g. model sdxl, prompt, size 768x768, steps 25, guidance 5, seed 12345, negative (optional), n 1 and response_format b64_json. Returned metadata includes requested dimensions, steps and seed. Images can still fail on insufficient VRAM/worker errors. Third-party compatible APIs may not support these optional Aiden-specific fields.

GitHub Pages hosts static files; it does not run Python, persistent research jobs, or GPU inference servers. Actual diffusion and controlled Python execution require your own running host. No unrestricted autonomous changes or arbitrary execution were added.

## Verification

See TEST_RESULTS.txt for this build. Browser tests simulate model/worker replies; genuine GPU inference, model downloads and your live GitHub/Render deployment need your own device testing. No external AI calls were made by the regression tests.
