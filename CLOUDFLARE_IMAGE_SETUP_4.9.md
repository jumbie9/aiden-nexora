# Aiden Aether 4.9 — Cloudflare images on Render

This release adds Cloudflare Workers AI FLUX.1 Schnell as a separate image backend. Keep the existing OpenRouter conversational model and key. Image prompts go to Cloudflare only after confirmation; generated images are validated and stored in Aiden's private gallery. No fallback to OpenRouter image generation.

1. Back up your existing Aiden data using the authenticated backup tools. Render's ephemeral filesystem may be erased on redeployment or restart; keep an independent copy of important data and images.
2. Sign into https://dash.cloudflare.com/ and choose your account. Open Workers AI and Use REST API. Create a Workers AI API token using the provided template, scoped to your account. Copy your account ID and token. Keep the token private.
3. Check the Workers plan and usage. Cloudflare documents 10,000 neurons/day of free Workers AI usage. This is not 10,000 images/day. On a paid plan further usage may be billed. Aiden does not meter or enforce the provider's daily free allowance. Do not enable a paid plan if you want zero provider charges.
4. Extract the GitHub-ready ZIP and upload its contents (not the outer folder) to the root of the main branch of your current GitHub repository. Preserve unrelated user content. Never upload tokens, data folders or passwords.
5. In Render, select your existing Aiden service > Environment. Add or change these values (without quotes):

| Key | Value |
| --- | --- |
| AETHER_IMAGE_PROVIDER | cloudflare |
| AETHER_IMAGE_MODEL | @cf/black-forest-labs/flux-1-schnell |
| CLOUDFLARE_ACCOUNT_ID | Your 32-character Cloudflare account ID |
| CLOUDFLARE_API_TOKEN | Your secret Workers AI API token |
| AETHER_IMAGES | 0 |
| AETHER_IMAGE_OFFLINE | 0 |

Keep your existing AETHER_PROVIDER, AETHER_MODEL, OPENROUTER_API_KEY and password. Remove conflicting legacy image-provider/model values or set them consistently with the entries above. Keep AETHER_PROFILE=cloud.

6. Save changes and manually deploy the latest commit if not deployed automatically. Open /healthz and verify version 4.9. Log into the main page. In Settings ensure cloud inference is selected and Image Studio offline mode is off. Refresh the browser.
7. In chat, type "Generate a realistic image of a tree in a sunny park." Click the confirmation to send to Cloudflare. The image should appear in chat and be available in your gallery. No separate image web server is required.

Troubleshooting: Missing or invalid credentials: recheck account ID and token, permissions and account scope. Allowance/rate-limit error: wait for the daily reset or provider rate limit; do not switch to a paid plan unless desired. Offline/local inference mode: enable cloud inference for this operation. If health shows an older version, inspect repository, branch and commit in Render. Never share a token in logs or screenshots.

Home setup: the local GPU backend remains available. If you deliberately run the launcher with --hybrid, set the Cloudflare variables above in the launching environment to use Workers AI (subject to inference mode, offline mode and local-image availability). Otherwise the launcher removes Cloudflare secrets from its child environment. Cloudflare requires internet and is not unlimited. For uncapped-by-provider image generation use your laptop GPU and local model, subject to hardware/storage and electricity.

Official documentation:
- https://developers.cloudflare.com/workers-ai/get-started/rest-api/
- https://developers.cloudflare.com/workers-ai/models/flux-1-schnell/
- https://developers.cloudflare.com/workers-ai/platform/pricing/

Validation: automated tests exercise the request/response and authenticated image-serving flow with a mocked Cloudflare API. Real Cloudflare synthesis and Render deployment require your credentials and have not been verified here.
