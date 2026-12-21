# Aiden Aether 4.18 — directed study and knowledge notebooks

This release extends the provider-independent language requests from 4.17
to explicit public subject study. It also provides local study notes for
both public subjects and catalog languages, including Guyanese Creole.

## What you can ask in chat

- I want you to learn about photosynthesis.
- Learn about computer networking.
- Show my study topics.
- Show study notes on photosynthesis.
- What have you learned about photosynthesis?
- Stop studying photosynthesis.
- I want you to learn the patwa of British Guyana.
- What have you learned about Guyanese patwa?
- Show language study notes on Guyanese patwa.

The app acknowledges and saves explicit, short public-topic requests locally
without waiting for OpenRouter. It refuses obvious private details, URLs,
credentials and long identifiers; only submit public subjects. If online
lookup is explicitly disabled for a message, it does not enroll a new public
topic. Ordinary questions do not enroll topics. The existing language
curriculum is separate; use "Learn Python" or "Learn Guyanese patwa" for it.

## How it studies

The new directed study notebook persists targets, attempt counts, source
records, retrieval dates and due dates in SQLite. It uses the existing
independent discovery worker rather than launching another network lane:
when a user-requested topic is due, directed and autonomous discovery
alternate. The existing language and diagnostic lanes still have independent
schedules. The language batch stays at eight targets by default, with the
previous two simultaneous public-reference fetches in cloud mode.

A public subject first gets an overview from the fixed Wikipedia adapter,
or searches fixed public sources if an exact article is unsuitable. The
next eligible directed round expands the source collection using Wikipedia
and arXiv in a bounded two-worker pool. More than one distinct source URL
leads to a scheduled 30-day review. If evidence is missing or insufficient,
a bounded retry is scheduled, preserving previous excerpts. A source-imposed
cooldown is respected. A duplicate request never bypasses its due date.
The notebook stores at most 100 topics and up to 12 distinct source records
per topic, with bounded text and dates.

Records must pass fixed publisher/URL-prefix and conservative lexical
relevance checks. These checks are not factual verification. Distinct URLs
do not necessarily mean independent or corroborating sources. arXiv entries
may be preprints. Existing longer excerpts are not replaced by shorter
search snippets. Local notebook reports supply the actual excerpts and
source links, not a model-invented learning report. Normal conversation
may receive relevant saved excerpts when the user explicitly names a
studied subject; these are not used to substantiate current-data requests.

Use Admin Lab > Research engine > Independent learning > Requested public
study subjects to monitor the queue. Resume independent learning if paused;
use Run next cycle or wait for the automatic interval. A directed request
does not enable networking or bypass global pause. If independent discovery
is active, the new request will eventually be selected, depending on dates,
other pending topics and source availability.

"Stop studying X" removes the matching directed notebook and cancels
future directed study of it. An in-flight result is discarded if the
request was removed. The existing general public library and prior
conversation history are retained; independent discovery may later
encounter the same public subject. This is not a global research block.

## Updating an existing 4.17 installation

Export a database backup before replacing files. Render ephemeral storage
can be lost on restart/redeploy. Unzip the complete source release and
replace the following ten runtime files in the corresponding GitHub
folders:

- nexora/config.py
- nexora/study.py (NEW FILE)
- nexora/store.py
- nexora/discovery.py
- nexora/engine.py
- nexora/assistant_tools.py
- nexora/languages.py
- nexora/metacognition.py
- static/index.html
- static/discovery_ui.js

Commit all
of them and deploy the latest commit on Render. No added package dependency,
API key or manual database migration is needed. Startup creates the new
tables without deleting existing data. For older versions, use the full
archive so previous fixes are not omitted. Keep your existing environment
settings. Actual background study requires server web access and
background research enabled, plus independent learning resumed.
Confirm /healthz reports version 4.18; then try the chat commands above.

## Limits and verification

This feature provides persisted public reference learning and retrieval,
not neural-weight training, ability to think like a human, or mastery of
a language. It does not fix provider timeouts for ordinary model-generated
conversation/translation. Direct acknowledgements and study reports need
no chat model; actual research still depends on public-source availability.

211 Python tests (202 previous plus 9 new) and 11 simulated JavaScript
tests passed. Python compilation and JavaScript syntax passed. Local real
Uvicorn cloud-profile testing, without OpenRouter credentials, public
network or background workers, verified startup, topic and Guyanese
language commands, reports with no fabricated evidence, authenticated status,
database backup and persistence across a server restart. The source
retrieval and scheduling tests use controlled fixtures; live Render
deployment, live source availability/throughput, real browser rendering,
and actual model training are not verified.
