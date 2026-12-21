# Aiden Aether 4.17 — requested language study

## Fix for the screenshot

Previously, "i want you to learn the patwa of British Guyana" was sent to
ordinary chat inference, and a free OpenRouter route could time out. The
language curriculum now accepts explicit study requests directly in chat.
The requested target is recognized as Guyanese Creole English (Creolese,
Guyanese patwa), ISO 639-3 gyn. Both British Guyana and British Guiana
wording are recognized. Unqualified "patwa" is ambiguous and asks for
clarification; it is not assumed to be Jamaican or Guyanese.

The acknowledgement is local; no model or web call is needed to record
the priority. It is saved in the existing SQLite database. The next
eligible study batch gives due requested targets priority, while preserving
normal mixed human/computer language study. At most half of the regular batch
is reserved for prioritized targets (one if the batch size is one).
Existing retry dates, refresh schedules, and public-source cooldowns are
preserved. Repeated requests are idempotent. Paused or offline configurations
remain paused/offline; a request never changes those settings.

The next study attempt retrieves a validated, bounded source reference
from the existing Wikipedia adapter. Guyanese Creole uses its actual
article title, with recognized alternative titles. Once indexed, the source
excerpt can be supplied to inference for relevant language questions,
including those using Guyanese patwa aliases. See the public language
identification references:
- https://glottolog.org/resource/languoid/id/creo1235
- https://en.wikipedia.org/wiki/Guyanese_Creole

Queuing is not learning completion. Reference indexing is not comprehensive
language training, and a single reference cannot establish fluency.
OpenRouter model weights are not changed. Ordinary model-assisted translation,
conversation and custom website generation can still experience provider
timeouts. Live public-source retrieval and real Render deployment are not
claimed to have been tested in this release.

## Update from Aiden Aether 4.16

1. Export your current database backup and preserve your existing environment
   settings. Ephemeral Render storage can be erased by a redeploy.
2. Extract the complete ZIP. Replace these five runtime files in their
   matching folders in your existing GitHub repository:
   - nexora/config.py
   - nexora/languages.py
   - nexora/assistant_tools.py
   - static/index.html
   - static/languages_ui.js
3. Commit the files and manually deploy the latest commit on Render. No
   dependency or additional API key is necessary; the existing store startup
   creates the new priority table automatically without deleting existing
   language data.
4. Confirm /healthz reports version 4.17.
   If upgrading from earlier versions, copy the complete source archive
   rather than only these five files; it includes the previous startup,
   conversation, parallel learning, and website studio changes.

For actual online background study, keep your existing AETHER_WEB=1 and
AETHER_BACKGROUND_RESEARCH=1 settings and Resume study in Admin Lab.
The existing batch settings are retained: 8 targets/round by default,
2 concurrent fetches in cloud mode, 4 locally, configurable within safe
limits. Source rate-limit restrictions still apply.

## Test

- Enter: i want you to learn the patwa of British Guyana
- Expect acknowledgement of Guyanese Creole (gyn) as a priority, not a
  request to wait for the chat provider.
- Ask "Show my requested languages" to get a local queue report.
- Open Admin Lab > Parallel language learning > Requested language priorities.
- When enabled, click Study next batch, or wait for the automatic round.
  A due target is prioritized; "queued", "reference indexed", and
  "retry scheduled" have different meanings. Public-source failures cause
  retry backoff rather than invented results.
- Try "Learn Python" or "Learn Jamaican patwa" as another independent
  curriculum target. Repeat the Guyanese request; only one priority entry
  should exist.
- Ask Aiden to translate a sentence into Guyanese patwa after indexing.
  Such translation uses the selected model plus any available reference;
  validate with native speakers rather than treating output as guaranteed.

## Verification

202 Python automated tests (195 prior plus seven targeted-language tests)
and 10 simulated JavaScript UI tests passed. Python compilation and JS
syntax checks passed. A real localhost Uvicorn process in cloud profile,
with isolated storage, no OpenRouter key and public web disabled,
acknowledged the exact screenshot request, exposed the requested target
and unchanged batch settings, then retained it and reported it after a
process restart. Public retrieval results, simultaneous fetch scheduling
and model independence are covered with controlled test fixtures.
Live Render, real browser rendering, and actual public-source throughput
were not tested. All source files are included; no API keys, model weights,
or user database are bundled.
