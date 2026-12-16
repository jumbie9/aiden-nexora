# Aiden Aether 2.7 — Local Image Studio
## Target
Your HP OMEN Ryzen 9 8940HX, 32 GB RAM, RTX 5060 laptop, 1 TB storage. No new hardware or commercial inference API is required for the intended local workflow. GPU compatibility and performance have not been verified on your actual device.

## Install
1. Extract this package to C:\AidenNexora21. Install Python 3.12, Ollama and current NVIDIA drivers as explained in SETUP_WINDOWS.md.
2. Run install.bat. If upgrading, stop the previous app, copy its data folder to the new folder (keep a backup). Do not overwrite your only copy. Existing chat, library and image files remain compatible.
3. Run install_images.bat, which installs CUDA-enabled PyTorch, Diffusers, PEFT and supporting libraries. If dependencies fail, follow the PyTorch installer instructions in the Windows guide.
4. Run start_with_images.bat. Open http://127.0.0.1:8000 and sign in with admin and the password displayed in the terminal.
5. Select Image Studio. Check the NVIDIA GPU display. A displayed GPU does not prove PyTorch CUDA compatibility.
6. Read the terms linked next to your chosen model. Click Download, or generate an image to download the required weights automatically. Model downloading can take a long time and use many GB. Allow at least 40–60 GB free across Python, model cache and image files as a conservative planning buffer; actual usage varies.
7. Choose SDXL Turbo, enter "a cinematic photograph of a tree in a misty forest", and click Generate locally. Keep the server running until done. The browser polls the background job. Images are saved to data/images.
8. To use a model from ordinary chat, select it in Image Studio and click Use selected model in chat. Enter "Generate an image of a mountain lake" in chat or click Generate image.

## Model choices and controls
| Model | Resolution | Steps | Guidance | Negative prompt | Local LoRA |
| --- | --- | --- | --- | --- | --- |
| SDXL Turbo | 512×512 | 1–8, default 4 | 0 | No | No |
| SDXL Base | 512/768/1024 per side | 1–40, default 25 | 0–12, default 5 | Yes | Yes |

Start with 512×512. Increase size only after testing available VRAM. CPU offload reduces VRAM pressure but may slow inference. Chat and image operations share one GPU lock. A seed is randomly chosen unless specified; repeatability can vary by device/software.

## Editing and history
Choose a previous image from Edit a previous image, or click Edit in the gallery. Describe the desired changes, choose a strength from 0.1–1.0, then generate. Higher strength changes more of the source. This is image-to-image generation rather than precise masked editing. History displays the latest 100 images; older files remain in data/images. Save downloads the PNG. One image job can run at a time. A completed image remains available after restart; job progress is in memory and interrupted jobs do not resume.

## LoRA
Only SDXL Base supports the optional local LoRA control in this release. Place a trusted SDXL-compatible .safetensors file in data/loras, then refresh the studio, select it and set influence. This app does not download arbitrary adapters or train LoRAs from scratch. Use models and adapters you have permission to use.

## Offline local operation
After model files are cached, turn on Offline image mode. This prevents further remote model retrieval by the image worker. It does not turn off the separate chat research engine; pause research or set NEXORA_WEB=0 for a fully offline chat session. For a forced offline image setting, run in Command Prompt:
    set NEXORA_IMAGE_OFFLINE=1
    start_with_images.bat
Use the Ollama provider rather than OpenRouter for local chat. Image prompts are not sent to an external inference provider. Model file downloads contact Hugging Face; the model files are not in the ZIP.

## Troubleshooting
- Run nvidia-smi and .venv\Scripts\python.exe -c "import torch; print(torch.cuda.is_available(), torch.version.cuda)".
- If CUDA fails, use https://pytorch.org/get-started/locally/ to choose a Windows CUDA build appropriate for your driver and GPU.
- If out of memory, use Turbo at 512×512, close other GPU programs, and restart Nexora.
- Model caching first loads and saves the pretrained Diffusers-format weights to data/image_models. Hugging Face's cache may retain another copy. Partial downloads may leave staging folders after abrupt process termination; remove only a confirmed abandoned staging folder while the app is stopped. If a model folder is incomplete, move it aside before retrying.
- The application requires supported model files in their original Diffusers format. Do not install unknown custom Python model code. The image worker loads safetensors and does not enable remote model code.
- If a model is gated or its license changes, comply with the publisher's requirements. Review https://huggingface.co/stabilityai/sdxl-turbo and https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0.
- Local inference provides flexibility for legitimate creative work; the app does not disable built-in model protections or guarantee moderation of outputs. Use lawful, consensual content and do not expose this personal server to the public.

## Cloud test
Deploy the existing Dockerfile using CLOUD_TESTING.md. GPU generation is disabled by default on cloud hosts. Browsing the studio and its controls is possible; actual image jobs require a CUDA-equipped environment. The source package is not a running cloud deployment.

## Developer verification
The automated tests use mock image workers, not actual GPU synthesis. They verify parameter constraints, authentication, offline controls, selection, download job handling, image history, editing request flow and existing chat functionality. Browser rendering, CUDA, model downloads, LoRA model compatibility and Windows scripts need testing on the laptop. The underlying SDXL model weights remain third-party.

## Optional private creative workspace
See CREATIVE_STUDIO.md. Start only on your local laptop using start_with_creative_studio.bat.
