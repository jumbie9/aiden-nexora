# Aiden Aether 4.10 — Image viewer

Click a generated image in chat, Image Studio preview/history or the regular saved-image gallery to open Aiden's image workspace. The toolbar offers Download PNG, Actual size / Fit to window, Open original, and Copy image / Share image when the browser supports the respective APIs. Chat also has a direct Download PNG link below the image. Close using the Close button, Escape, or clicking the backdrop. The viewer reports native pixel dimensions. Downloads use the stored original PNG (not a screenshot or resized preview); authenticated image endpoints remain private. No regeneration or image credits are needed for view/download. Native share sends the actual file only to a destination you select; it does not create a public image link. Clipboard and native sharing depend on browser support and permissions. The separately locked Creative Studio is unchanged.

## Updating Render
1. Export knowledge/images via Admin Lab before redeployment, especially if using a free ephemeral filesystem.
2. Extract the complete ZIP and upload its contents to the root of the active repository branch. Keep existing Render environment variables and API keys. Do not upload runtime data or credentials.
3. Redeploy the latest commit. Confirm /healthz returns version 4.10 and refresh the browser (hard refresh if necessary).
4. Generate an image using the existing Cloudflare configuration. Click the picture; try Download PNG, fit/actual-size toggle and Close. If an old chat image disappears after reload, check Admin Lab > Image hosting for any remaining saved file. This update does not add image message persistence or change Render storage behavior.

## Verification
148 Python tests pass, including authenticated PNG attachment response (byte-for-byte equal to the original) and viewer script access. Seven simulated JavaScript tests pass, including viewer selection, original download URL, zoom-state toggle, optional copy/share handling and close/focus restoration. Frontend syntax and Python compile checks pass. A real Chromium integration test is included as tests/browser_image_viewer.py but was unable to run here because no usable Chromium executable was installed. Real visual layout, OS sharing, clipboard, actual provider generation and Render deployment are not verified by this release.
