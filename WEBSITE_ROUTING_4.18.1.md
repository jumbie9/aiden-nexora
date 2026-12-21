# Aiden Aether 4.18.1 — HTML website routing hotfix

The reported prompt was:
"write me a simple html hello world site and display here"

Version 4.16 introduced a local Hello World HTML template, but its exact
template matcher did not include the noun "site". The screenshot wording
was therefore treated as a custom page and sent to the cloud model.
The 4.18.1 matcher recognizes the exact wording, "site", "web site",
common polite phrasing, quoted Hello World text, comma punctuation,
and display/preview requests. It retains the same actual HTML file,
sandboxed iframe preview, view-source and download paths. No model or
public network call is made for the supported basic templates.

Other site-authoring requests, including a custom gallery, color,
weather integration, form, or business page, still use the selected
model and the existing static HTML sanitizer. The hotfix does not invent
a custom page after a provider timeout. Questions about how to build
sites, negated requests, and standalone "Write Hello World" do not
automatically trigger webpage authoring.

## Update from 4.18

Back up your existing database, then replace these three files in the
matching repository folders:
- nexora/web_studio.py
- nexora/config.py
- static/index.html

Commit all three on GitHub and manually deploy the latest commit on
Render. No new library, API key, or data migration is required. The
complete ZIP retains 4.18 public study, all language learning features
and earlier startup and preview fixes. If updating from an older version,
use the full ZIP rather than only these three files.

Check that /healthz reports version 4.18.1. In chat, enter the exact
screenshot prompt again. Expect a local-generation confirmation, the
Hello World static webpage in the existing inline preview, View HTML
source and Download HTML controls. Refresh the page and check history.

## Verification

213 Python automated tests (211 prior plus two website-routing tests)
and 11 simulated JavaScript tests passed. The exact screenshot prompt
and six natural language variants returned authenticated HTML previews
and matching downloads without any inference or public lookup calls.
Custom and unrelated requests were tested for correct routing.
Python compilation and JavaScript syntax checks passed.

An actual Uvicorn localhost cloud-profile server, without OpenRouter
credentials and with public web/background research disabled, passed
the exact prompt, 4.18.1 health response, preview HTTP and sandbox
headers, matching download, saved artifact history and prior language
and directed-study status. Live Render has not been redeployed here.
Real Chromium rendering was attempted but the environment's Chromium
launcher points to a missing executable; the optional real-browser
smoke test remains included. The UI path was checked by simulated DOM
tests, not a successful real-browser session.
