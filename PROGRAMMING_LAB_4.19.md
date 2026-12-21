# Aiden Aether 4.19 — Programming Lab and expanded capabilities

This release replaces misleading generic capability responses with a
configuration-aware local report and adds actual programming facilities.
It preserves the earlier persistent memory, language learning, directed
public-topic study, static website preview, live information adapters,
ranking improvement and backup features.

## Chat tests (no extra model key for the basic local examples)

- What are the things you can't do?
- Can you write your own code?
- Write me a simple Python hello world script and run it here.
- Run Python: print('Hello World')
- Write a Python script that calculates a small task.

A simple Hello World template is generated locally. Other Python
generation requests use the selected model, and can still experience
provider downtime. A Python file is saved in the persistent Programming
Lab workspace, shown as text and offered as an authenticated download.
The app reports syntax results honestly rather than claiming the source
works. Explicit "and run it" wording invokes only Safe Python; full
Docker execution is never started by chat.

## Admin Lab > Programming Lab

1. Enter a program request and filename. Generate Python, or edit text
   and choose Save editor as program. Files are immutable records; saving
   creates a new record.
2. Open a saved file. Run saved program in Safe Python or (on the local
   deployment only, when enabled) full Python in isolated Docker.
   Confirm execution of the exact stored program. Unsaved editor edits
   are not included.
3. Upload a UTF-8 text file (TXT, MD, CSV, JSON, Python, JS, CSS, HTML,
   XML, YAML/YML) to read locally. No arbitrary host paths, private
   accounts or remote URLs are accessed. Uploads are stored in the
   SQLite workspace. Do not upload credentials or sensitive identifiers.
   The file is never sent to the selected model merely by opening it or
   asking an ordinary chat question. Analyze selected upload requires
   explicit confirmation that the selected file and question will be
   sent to the model provider, which may retain submitted content.
   Delete removes the workspace record. Backups, external provider
   retention, and any prior saved conversations are not erased by deletion.
4. For self-development, select one of the supported application source
   modules: typing, conversation, calculator, languages, study, or
   website studio. View current source. Enter a focused improvement and
   confirm sending that selected module and goal to the selected model.
   A small exact-match replacement is proposed. The app saves the
   candidate, base hash, candidate hash, syntax result and unified diff.
   Review the diff. Approve proposal for export authorizes downloading
   that exact syntax-checked revision, only while its base is unchanged.
   Run regression tests separately before committing it to GitHub and
   deploying. This lab does not install arbitrary core patches in the
   running app. The existing controlled ranking updater remains separate.
   Syntax validation is not proof of functional correctness or safety.

The workspace is bounded to 80 records and 64 KiB per UTF-8 text/source
file. Files, source proposals and execution reports reside in the
existing SQLite database and are covered by database backups. Render
ephemeral storage can disappear; retain a private backup and configure
persistent storage on a suitable host. Do not commit backups to GitHub.

## Execution modes

**Safe Python:** available on Render and locally. This is a constrained
AST interpreter, not unrestricted CPython. It supports bounded numeric
and text operations, assignments, simple lists, comparisons, if, for,
range, print, selected pure built-ins and simple f-strings. It rejects
imports, object attributes, arbitrary functions, host files, sockets,
process execution, while loops and other unsupported syntax. Size,
operation, range, collection and output caps stop resource-heavy scripts.
A successful run reports completion, not proof of correctness.

**Full Python:** available only on a local install with Docker present
and explicit AETHER_CODE_DOCKER=1 before starting the server. Prepare
the official Python image locally (docker pull python:3.12-slim) before
enabling this workflow. The explicit execution uses the approved local
image, --pull=never, no network, read-only root filesystem, no bind
mounts, no host or account credentials, no capabilities, non-root UID,
resource/time/output limits, and container cleanup. It is not a guarantee
against all sandbox vulnerabilities; run only code you intend to test,
on your own trusted local setup. It cannot run on the Render cloud
profile, and the app must not be given a Docker socket or elevated host
permissions. Docker execution has not been exercised on real Docker in
this workspace. The Docker command and output cap have fixture tests.

## Real-time information, memory and honesty

Aiden already stores explicit notes and history in SQLite, subject to
actual storage retention. Live weather, headlines, public research and
stock quotes use configured public providers when requested; current
stock/market information depends on its configured entitlement and
timestamps. Never represent old data as live. Private-account access
requires a separately authorized integration; none is added by this
release. Empathetic language is supported, not proof of subjective
consciousness. The app should acknowledge uncertainty, not invent
unsupported facts or pretend to have performed actions.

## Upgrade from 4.18.1

Export a private database backup. Extract the full ZIP and replace
these nine runtime files in their matching GitHub directories:
- main.py
- nexora/config.py
- nexora/store.py
- nexora/assistant_tools.py
- nexora/code_lab.py (NEW)
- nexora/safe_script.py (NEW)
- static/index.html
- static/app.js
- static/code_lab_ui.js (NEW)

Commit all files and deploy the latest commit on Render. No added
pip dependencies or API keys are needed for the built-in local features.
Existing SQLite tables remain; initialization creates the new workspace
table. For earlier versions, use the full ZIP rather than only the
delta above. Verify /healthz version 4.19, sign in and test the chat
commands and Programming Lab panel. Full local Docker execution is
optionally enabled only during local installation; do not add Docker
host credentials or socket access on Render.

## Verification

225 Python automated tests (213 prior + 12 new programming tests)
and 12 simulated JavaScript tests passed. Syntax checks passed.
On actual local Uvicorn in cloud profile without public web, background
research or OpenRouter credentials, verified startup, local capability
report, created and downloaded Hello World source, explicit chat and
Admin Lab Safe Python execution, private text upload, authorization,
database backup, persistence after restart and the prior eight-target
language batch. Fixture tests verified file boundaries and explicit
model-share consent, exact revision/hash review, stale rejection,
no modification of running source, sandbox command/output restrictions,
and safe interpreter rejection of unsafe/oversized operations.
Real Docker, real browser rendering, live model/API availability, and
Render redeployment remain unverified.
