# Aiden Aether 4.4 — Experimental cognitive workspace

Engineering research inspired by global workspace and predictive processing, not an implementation or test of subjective experience. No consciousness meter, genuine feelings, independent desires or unrestricted self-modification is claimed.

## Upgrade
1. Export database and ordinary gallery files privately before updating; free Render storage may disappear during deployment.
2. Extract this ZIP and upload its root files to the connected private jumbie9/aidens-atlas-cloud GitHub repository, branch main. Do not upload backups, secrets or personal avatar images.
3. Keep existing working AETHER_PROFILE=cloud, AETHER_PROVIDER=openrouter, AETHER_MODEL, AETHER_PASSWORD, OPENROUTER_API_KEY settings. Keep AETHER_WEB=1 and AETHER_BACKGROUND_RESEARCH=1 and resume independent discovery in Admin Lab if you want self-selected research attempts. Background web research is off by default in the Dockerfile unless configured.
4. AETHER_COGNITION=1 (default) enables the operational workspace. AETHER_COGNITION_SECONDS=60 (default; range 30–600) controls periodic local database snapshots. No inference or network request is required for snapshots. Workspace pause does not pause ordinary conversation or independent research; manage those separately.
5. Deploy the latest commit. Check /healthz for version 4.4 and profile cloud. Open Admin Lab > Cognitive workspace.
6. Home native launchers remain available. Retain the database on the drive. SQLite backup and portable export include workspace tables.

## What is implemented
- Persistent shared workspace for structured signals, measured application state and forecasts.
- Recent signals compete using salience and age; the winning signal is available as context to the conversation model and to Admin Lab. This is not a private chain of thought.
- The existing discovery engine selects public subjects without user-supplied topics. Before a research attempt the workspace records a probability of receiving at least one source record, based on prior attempts with the same discovery origin and a Beta(1,1) prior. Observed results update statistics exactly once. Diversity and novelty remain primary; retrieval probability breaks later ties.
- Interrupted attempts are not counted. Mean Brier loss measures squared prediction error for evidence retrieval, not factual truth or consciousness. No score is shown before attempts.
- Chat signals contain mode and source count, not the user's prompt or response. Forecasts contain public discovery titles. Existing chat memory behavior is unchanged.
- Admin Lab shows actual operational focus, forecast outcomes, pause/resume and manual state refresh. Existing controlled ranking-code test and rollback remains local and opt-in. No arbitrary code execution or changes to permission controls.

## Try
Show your workspace
What is your current focus?
What are you working on?
Show your research goals
What are your limitations?

These deterministic responses report real operational state. A normal model response is not evidence of subjective experience.

## Suggested experiments
Pause workspace, send a chat request and verify no new signal, resume and repeat. Enable independent discovery; watch forecasts and outcomes. Compare the pre-attempt probabilities with observed outcomes and mean Brier loss over many trials. Download a backup; the workspace tables are included. Compare behavior under enabled and disabled workspace modes using repeatable engineering tests rather than AI self-reports.

## Research context
Butlin et al. (2023), Consciousness in Artificial Intelligence: Insights from the Science of Consciousness: https://arxiv.org/abs/2308.08708.
Cogitate Consortium (2025), Adversarial testing of global neuronal workspace and integrated information theories of consciousness: https://www.nature.com/articles/s41586-025-08888-1.
This prototype implements an event workspace and retrieval prediction loop, not formal IIT, neuronal predictive processing or a scientific consciousness test.
