# Aiden Aether 4.6 — independent learning and automatic ranking-code improvement

## What is really implemented

- Background discovery selects public topics, retrieves evidence through existing public APIs, stores excerpts and branches into related subjects. No user-assigned topic is necessary. Source provenance is checked; that is not independent proof of truth.
- From the indexed public library, Aiden constructs weakly supervised title-to-document training pairs. These are retrieval relevance signals, not fact labels. A stable URL-based split reserves validation query documents. User ratings add a separate signal. Small or biased data and repeatedly reused validation sets may overfit; better proxy scores do not guarantee better real answers.
- Every improvement cycle generates arithmetic ranking-code candidates. Optionally the selected chat model proposes one additional candidate from the current restricted source and aggregate training statistics. No private chat, raw web content, keys or arbitrary tool commands are supplied to this model call.
- A bounded parser/interpreter accepts one Python-shaped function rank_score(matches, length) with one arithmetic return expression. It rejects imports, loops, calls, attribute access, I/O and nonnumeric data. Generated source is not executed with Python exec/eval in the cloud. This is not a general-purpose sandbox. On the local host the existing Docker checks remain mandatory in addition to interpretation.
- Candidates are selected on training scores, checked against fixed holdout benchmarks, source-rating holdout and independent library validation proxy. A strict improvement without tested regression is required. Nothing is installed if validation fails. Actual ranking.py is atomically replaced, affects stored knowledge retrieval, and is versioned with a prior source, digest and cycle log. It is not a rewrite of the application's core. New user validation feedback can trigger rollback and pause. A manual rollback button restores the immediately previous automatic revision.
- Latest revision and previous revision are included with the database in the authenticated export. History retains up to 30 cycles.
- Retrieval learning and continuous knowledge accumulation are real changes to the application, not model-weight retraining. Neither OpenRouter's hosted LLM nor the local base model is fine-tuned by this release. No unrestricted autonomous rewrites, consciousness, or guaranteed performance gains.

## Render: upgrade

1. Sign in at https://aiden-nexora.onrender.com and export existing data from Settings > Learning & memory. Save privately before deploying. Existing cloud ephemeral state can disappear.
2. Extract the GitHub-ready ZIP and upload its contents at the root of the main branch of your actual Render-linked repository (previous deployment used jumbie9/aidens-atlas-cloud; verify in Render Settings). Commit the upgrade. Do not upload private backups, data, models or keys.
3. Render > Environment: keep existing password, model, and API keys. Set these new or existing values:
   - AETHER_WEB=1 (public research permitted)
   - AETHER_BACKGROUND_RESEARCH=1 (enable background discovery worker)
   - AETHER_CLOUD_EVOLUTION=1 (permit restricted code evolution in cloud profile)
   - AETHER_RESEARCH_SECONDS=900 (15 minutes between scheduled discovery cycles, min 60 seconds)
   - AETHER_EVOLUTION_SECONDS=1800 (30 minutes between scheduled improvements, min 300 seconds)
   - AETHER_MODEL_EVOLUTION=0 (recommended initial setting, deterministic generated candidates). Change to 1 if you want optional model-generated candidates, using your existing provider. Each improvement attempt can consume model quota/credits; no new key required.
4. Deploy the latest commit. Check /healthz for version 4.6 and profile cloud.
5. Open Admin Lab. In Independent learning, resume research if globally paused and enable independent learning if disabled. Click Run next cycle for a direct test. Public research runs without a supplied subject.
6. In Autonomous improvement, click Enable automatic updates, read the confirmation, then Run cycle now. Observe test results, generated source, library pairs, feedback pairs and prior cycle history. "No improvement" is expected if nothing passes the gate. Do not expect code to change on every cycle.
7. Ask "What have you learned?" and "Can you rewrite your own code?" in chat. These commands report actual application status, not a fictional capability.
8. Test Restore previous ranking after a deployment. It restores the old source and pauses automatic updates. Resume explicitly when ready.

Render only runs background cycles when the service is awake and operating. Ephemeral storage is not a durable host for continuously accumulating training data; export regularly or migrate to persistent storage. Live Render availability, billing, model calls and source-provider availability were not validated in the test environment. No service or subscription is purchased.

## Local HP OMEN

Use the same existing portable setup and local Machine launcher (or bootstrap's allow-improvement option). For actual native/Docker execution, install the documented local prerequisites and prepare the Docker image. For offline use, leave public web access off; existing library examples can still feed ranking changes if enabled. The optional model proposal uses the selected local model when local inference is configured. GPU hardware is not required for deterministic ranking candidates, but model inference has its own requirements. This update does not start any additional hardware or train model weights.

## Verification

See TEST_RESULTS.txt. Mock external inputs test logic, not the real internet. No claim of unlimited learning, verified truths, unrestricted rewriting or guaranteed intelligence increase.
