# Aiden Aether 4.8 — hybrid inference and single-prompt workflows

## Upgrade cloud test
1. Export your previous data using Settings > Learning & memory. Retain the private backup. Extract the GitHub-ready ZIP and upload its contents at the root of the existing Render-linked repository (check source/branch in Render settings).
2. Keep previous passwords, API keys, model configuration and learning options. The Docker build installs the new PDF and Word libraries from requirements.txt.
3. Deploy latest commit. /healthz should show version 4.8, profile cloud.
4. Settings > Connections > AI execution mode: choose Cloud inference, then Save changes. The existing OpenRouter key and configured chat model are used. Optional AETHER_CLOUD_MODEL overrides only the cloud chat model. Keep existing AETHER_IMAGE_PROVIDER=openrouter and AETHER_IMAGE_MODEL if using cloud images, and turn off Image Studio offline mode. Cloud inference, image generation and general search depend on configured providers and quotas; no subscription is purchased.
5. Local inference only is not available on the ordinary Render cloud profile. The switch does not connect to your laptop remotely. You run this same application on your laptop later.

## One prompt
Try: Calculate 12+7 and create a PDF report and generate a picture of a tree.
This uses exact local calculation, creates a real PDF, then asks for confirmation before an optional cloud image job. The answer, image and download link appear together. If image generation is declined/fails, the other results remain.
Try: Research oak trees, explain how they grow, generate a realistic picture of one, and create a PDF report.
If public research is configured, the text task uses the existing evidence engine; the file is rendered from the text answer and returned sources. The image is returned separately in chat/gallery, not embedded in the PDF. A detected current-information failure does not generate a document from an unavailable answer.
Try: Explain the solar system and create a Word document.
Try: Explain photosynthesis and create a Markdown file and create a text file.

Supported outputs: text, one image, PDF, Word DOCX, Markdown, plain text, voice (existing browser voice), existing research and direct tools. Chained explicit action clauses are recognized by a conservative parser, not arbitrary open-ended agents. Multiple subtopics are combined into one text inference, not independently verified reasoning chains. General code writing is text, not arbitrary execution. No video generation, slide generation, or spreadsheet output added. Download links persist in chat history; completed image files remain in the gallery. The reports contain written content and retrieved source references if available. PDF uses standard fonts; some scripts may require additional fonts.

## Local and hybrid home setup
Use the existing START_WINDOWS.bat / START_MAC.command / START_LINUX.sh installers. Choose the full installation for local image models. Read START_HERE.md. Existing local hardware requirements still apply.
Normal launcher = native inference, no inherited OpenRouter key. Settings > Connections > Local inference only uses the native model (or a loopback Ollama endpoint in legacy installations) and local image worker; never sends a request to OpenRouter. Public web lookup is independent. For completely offline use launch with --offline, choose Local inference only, ensure models downloaded and use a local browser speech voice.
For actual switching on the home host, configure your existing OPENROUTER_API_KEY in the environment of your terminal, optionally AETHER_CLOUD_MODEL (for chat) and AETHER_IMAGE_MODEL (for image generation), then launch with --hybrid:
 Windows: START_WINDOWS.bat --full --hybrid
 Linux: bash START_LINUX.sh --full --hybrid
 macOS: bash START_MAC.command --full --hybrid
This flag is per-launch and preserves the key in memory/environment only, never writes it into a preference or backup. If an image model is supplied, the cloud image adapter is enabled for this launch. Explicit Cloud mode chooses cloud text and images; explicit Local mode chooses local text and images, and fails rather than falling back to cloud when the local model/image worker is unavailable. Configured defaults preserves previous launch behavior, including local-first image routing when configured. --offline takes precedence over --hybrid for inherited cloud key access.
A restored setting may be unavailable on the destination host; choose a supported mode in Settings. To stop using external inference on a hybrid-launch host, save Local inference only, or restart without --hybrid. No hosted server is created by the switch.

## Operational limits
Cloud and local installations do not synchronize their running databases. Move knowledge and document files using the existing authenticated export and verified local restore procedure. Model weights are not included in the small source ZIP. Document downloads are authenticated; backup includes generated artifact files and their chat references, and is private. Document files are capped at 10 MiB each, 200 stored files. There is no automatic deletion. Cloud storage may be ephemeral; export regularly. The existing autonomous learning and restricted ranking-code evolution are unchanged. No LLM weight training or unrestricted program execution is added.
