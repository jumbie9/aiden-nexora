# Aiden Aether 4.24 — Vision Mini

Aiden now includes the same four compact learned image-generation models as Image Hub 1.1. They are independently trained, original synthetic landscape models. The files are included in the source, rather than fetched from a third-party AI service.

## Browser (GitHub Pages or full Aiden)

Upload the 4.24 Pages edition to your existing aiden-ai-engine GitHub Pages repo, replacing files. Or deploy the full 4.24 backend to your existing Aiden Render repository. No backend GPU or browser WebGPU is required for Vision Mini. Check the title/version and refresh Ctrl+F5. In chat, try:

- Generate a neural image of a tree at sunset
- Generate a neural image of a pine forest at night
- Generate a neural image of mountains at dusk
- Generate a neural image of sunset

Explicit "neural image" requests use Vision Mini, not OpenRouter, Cloudflare, the browser chat language model, or the server GPU provider. The regular image routing and procedural tool remain available. On first use, the browser fetches the selected subject's ~1.2 MiB weights from the same origin, verifies SHA-256, then generates 96×64 pixels and upscales to 768×512 PNG. You can download the generated image. Unsupported prompts return an honest limitation rather than an invented image or paid fallback. No model calls are made externally. The rendered images are not automatically saved to server history.

The four subject models use quantized trained MLPs and learned RGB bases. Training source: tools/train_vision_mini.py, optional NumPy/Pillow dependencies, not required for inference. Original synthetic training set 1,344, held-out 144; aggregate held-out RMSE 0.03689 on normalized RGB. That is only a measure against a synthetic teacher. Detailed or arbitrary scenes, faces, realistic photos, image editing, and general text-to-image diffusion are not implemented by Vision Mini. The original full SDXL GPU workflow is retained for those capabilities once a compatible model is installed.

## Owner-operated CPU engine API

The existing local independent API now advertises "vision-mini" even with the GPU image worker disabled, if all assets are installed. It accepts authenticated POST /v1/images/generations:

```json
{
  "model": "vision-mini",
  "prompt": "A tree at sunset",
  "size": "768x512",
  "seed": 42,
  "n": 1,
  "response_format": "b64_json"
}
```

The API runs the actual learned weights with a Python CPU decoder. It does not import PyTorch or Diffusers for Vision Mini. It returns a PNG, seed, size and selected subject model. It rejects diffusion steps, guidance and negative prompts for this model. The normal API key and local loopback restrictions apply; no credentials belong in GitHub.

To use it through the existing independent provider after starting your own API:
```
AETHER_IMAGE_PROVIDER=independent
AETHER_ENGINE_IMAGE_MODEL=vision-mini
AETHER_ENGINE_IMAGE_SIZE=768x512
```
Use your existing private ENGINE_URL and ENGINE_KEY configuration. Clear any previous ENGINE_IMAGE_STEPS and ENGINE_IMAGE_GUIDANCE environment variables. The URL is the running engine API, not GitHub Pages. The default loopback local API is still the recommended private path. For remote access, configure secure owner-managed ingress; do not publicly expose unauthenticated inference endpoints. The 4.24 full app browser Mini needs no API at all.

Image Hub 1.1 is the separately packaged upgrade to your already deployed aiden-image-hub repo; retain its existing public catalog and assets folder. Use it for model downloads and permanent opt-in public image publishing.
