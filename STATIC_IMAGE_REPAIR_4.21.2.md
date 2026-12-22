# 4.21.2 — Fix browser image asset delivery

Root cause: 4.21.1 added static/browser_images.js and its script tag, but the authenticated static route in main.py had not added this JavaScript filename to the allowlist. The HTML could load while the image tool returned 404. Natural image requests silently went to the text-only browser model. This was a release defect, not a model limitation or a user settings problem.

Changes:
- Added browser_images.js to the authenticated route allowlist. Other unknown files still return 404 and authentication remains required.
- Added a frontend asset validation function to startup and the Docker build smoke test. It verifies required files and all same-origin static files referenced by both main and gallery HTML, preventing that class of incomplete deployment.
- Versioned main-page static URLs, kept no-store headers, and added a visible status ("Local image tool ready · simple illustrated PNG scenes"). If the script fails to load, the default status warns the user and obvious image requests no longer silently reach Qwen.
- Added HTTP regression tests that verify every referenced asset returns 200 and the browser_images.js route requires authentication. No model or provider changes.

Deploy: back up private data if necessary; extract the complete release ZIP and replace matching files in the existing GitHub source repository. If manually updating only affected runtime files, these seven files must go in their exact original folders:
main.py; Dockerfile; bootstrap.py; nexora/config.py; static/index.html; static/app.js; static/browser_images.js.
Also include new tests and documentation for the complete release. Do not place source in an extra nested folder or upload the ZIP directly to GitHub.
Render -> Manual Deploy -> Deploy latest commit. Confirm /healthz says 4.21.2. Hard refresh. The Conversation panel should display "Local image tool ready · simple illustrated PNG scenes". Select Use browser AI, then generate an image of a tree. The image should appear as a procedural 768×512 PNG with download control. No new environment variables or API keys are required if using the existing independent configuration. If the local image status still warns after deploying, confirm the exact seven files were replaced and the correct commit was deployed.

Verification: 243 Python tests, 15 JavaScript test scripts. A real local Uvicorn service with the cloud/browser/independent profile responded with version 4.21.2. All 17 main-page versioned assets were retrieved with authenticated HTTP 200, and the exact served browser_images.js was evaluated with a real Canvas raster implementation to generate a valid 768×512 tree PNG. Mocked UI tests cover routing and the missing-script guard. Real Render deployment, end-to-end browser UI on target computer, and owner GPU diffusion inference remain unverified. Procedural nature illustrations are not general AI images.
