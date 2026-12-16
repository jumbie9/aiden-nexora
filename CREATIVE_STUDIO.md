# Aiden Nexora 2.5 — Creative Studio
This release adds an opt-in, local-only private art workspace. It does not disable model safeguards, add a pornographic model, or provide a mechanism for generating explicit sexual imagery.

## Start
1. Extract the ZIP to a new folder. Stop any older Nexora instance. If upgrading, back up the old data folder and copy it to the new installation.
2. Run install.bat and install_images.bat if needed.
3. Run start_with_creative_studio.bat on your Windows laptop. This sets a process-local flag and starts the app bound to 127.0.0.1.
4. Open http://127.0.0.1:8000 and sign in as admin with your generated password.
5. Open Admin Lab, scroll to Creative Studio, read and check the 18+ confirmation, then click Enable for 30 minutes.
6. Open Image Studio and scroll to Creative Studio. Choose a preset (classical figure study, classical sculpture, anatomy illustration, gothic horror, or film noir), choose SDXL Turbo or SDXL Base, and optionally enter a seed. Click Create private artwork.
7. The first generation may download model weights if needed, unless offline image mode is enabled. Read model terms in Model manager first.
8. Finished images appear only in the separate private gallery. Save downloads an image and Delete removes the image and its metadata from the app folder.
9. Click Lock when finished. Mode expires after 30 minutes and starts locked after restart.

## Privacy and safety boundaries
- The mode requires the local launcher, a loopback connection, admin authentication, age self-attestation and active 30-minute unlock. It does **not** independently verify age or implement multiple user accounts.
- Private images and metadata are stored in data/private_art; they do not appear in standard Image Studio history and are unavailable through the regular image URL. Private image and job routes return access errors when locked. The UI clears private thumbnails on navigation and checks the lock periodically (15 seconds while the studio is open). A previously downloaded copy or screenshot cannot be revoked.
- The session is single-admin and process-wide; it is not an independently authenticated per-browser account. An active session may be accessible to the same authenticated admin on another local browser. Files are not encrypted; use OS account access controls and disk encryption if needed. Deleting a file is not guaranteed secure erasure.
- The private workflow uses server-defined, nonsexual presets, not arbitrary prompts, custom LoRA or safety overrides. It does not claim to automatically classify or verify the legality of model output. Review creations and use only lawful content.
- Model selection, image worker, existing ordinary chat, regular Image Studio, local inference, research, memory and Admin Lab features are unchanged. Regular image generation still has its existing custom prompt controls; Creative Studio does not change the models' capabilities or protections.
- If you lock during generation, the job can finish and save to private storage, but results remain locked until the mode is enabled again. Back up the entire data folder while the app is stopped if desired; the SQLite download does not contain image files.
- Do not enable this mode on a public server or proxy the loopback interface to other machines. Cloud testing keeps the mode unavailable.

## Validation
19 automated tests passed, including local-only access, confirmation, expiry, private gallery isolation, authenticated image/job access and deletion. The tests mock the GPU worker; no actual image synthesis, Windows installation, browser rendering or age verification has been performed.
