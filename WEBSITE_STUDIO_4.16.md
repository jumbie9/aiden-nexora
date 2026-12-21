# Aiden Aether 4.16 — static website studio

This release addresses the reported chat request:
"write a simple html hello world website and display it here".
The selected OpenRouter free route timed out; the previous app also lacked an
HTML artifact type and an inline webpage preview. The exact request now takes
a deterministic local template path without contacting OpenRouter or public
research services. It creates a real HTML artifact, displays a sandboxed
preview in the conversation, and offers source viewing, copying, and download.

Other explicit static website/HTML authoring requests can use the currently
selected inference provider. The system sends only the requested design and
fixed instructions, not stored chat history or saved notes. It validates the
result and rebuilds a static allowlisted document. Requests needing a custom
model design can still fail if the provider is unavailable; there is no silent
model change, paid fallback, or fabricated custom site. Ordinary chat and the
existing 45-second cloud deadline remain unchanged.

## Security and scope

Server-generated and restored HTML is parsed/rebuilt before preview or
download. Script elements, scriptable SVG, embedded frames, form elements,
event attributes, external URLs and unsafe CSS constructs are removed.
Previews use an authenticated same-origin endpoint, an empty iframe sandbox
(no script, same-origin or top-navigation permissions), and a restrictive
Content-Security-Policy. The main app remains protected against framing.
HTML files are returned as attachments through the existing authenticated
artifact route; the sanitized standalone file includes a restrictive meta CSP.
Code is shown as text, never inserted into the conversation DOM.

This is static HTML/CSS only, not a JavaScript execution environment, web
hosting service, arbitrary code runner, live data integration or deploy tool.
It deliberately excludes forms, remote resources and active controls. It uses
the existing bounded artifact directory, chat history and export mechanisms.
Artifacts survive only as long as the database and artifact files remain
available; Render ephemeral storage can be lost at redeploy.

## Install over a working version 4.15

Back up first. Extract the full ZIP and replace the following eight runtime
files in the repository/branch connected to Render:

- Repository root: main.py
- nexora/: config.py, assistant_tools.py, workflow.py, web_studio.py (new)
- static/: index.html, app.js, style.css

Copy each into its matching folder, commit and redeploy. No extra environment
variables, API keys, dependencies or database migration are required.
The full archive retains the previous 4.14 startup/chat fixes and all 4.15
parallel-learning files for fresh installs. If updating from an older release,
include the previous fixes rather than only the listed 4.16 delta.

Expected health response: {"status":"ok","version":"4.16","profile":"cloud"}.

## Test

1. Sign in and enter the exact screenshot request shown above.
2. Expect a short local-generation answer and the static Hello World preview.
3. Open View HTML source and compare the HTML with the Download HTML artifact.
4. Refresh the page and confirm the saved conversation preview returns.
5. Try "Create a website for a bakery with a simple menu" to use the selected
   model. This can still time out if the provider is unavailable.

## Verification

195 Python tests passed (188 prior tests + seven HTML studio tests);
10 simulated JavaScript tests passed; Python and JavaScript syntax checks
passed. An actual localhost Uvicorn process in cloud mode, isolated temporary
storage, no OpenRouter API key, and disabled public web/background workers
returned HTTP 200 for the exact prompt, preview, download, history, health
and language status. The exact local generation request took about 4 ms
in that one controlled HTTP test; this is not a live Render speed guarantee.
Authentication, CSP, sanitization, persistent artifact metadata, export,
custom-generation routing and timeout behavior were covered using fixtures.
The optional real-Chromium test is included but could not run because the
workspace's Chromium launcher points to a missing executable. Actual browser
rendering, live Render and live OpenRouter performance remain unverified.
