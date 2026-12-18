# Aiden Aether 3.1 — natural conversational mode
Aether no longer performs public web research automatically on each chat request. This replaces the earlier default behavior in 3.0 and before.

## Upgrade
1. Download the knowledge database backup.
2. Extract the ZIP and upload only the contents of Aiden_Aether_3.1 to the existing private GitHub repository. Keep PRIVATE_AVATAR_DO_NOT_UPLOAD out of the repository.
3. Keep your existing Render settings and API key. Deploy latest commit and refresh the browser. Confirm the application header reads 3.1.
4. No special configuration is required to enable natural conversation. Normal chat does not call Wikipedia/arXiv. Internet research stays available for explicit requests (AETHER_WEB=1 or NEXORA_WEB=1).
5. Independent background learning and optional crawler are separate from chat. They may still make public-source requests on their schedule even while you are chatting. Global settings or Admin Lab can pause them.

## Try conversational prompts
- Hey, how are you?
- I have had a difficult day. Can we talk?
- I need your honest opinion about this plan.
- What are the advantages and disadvantages of my idea?
- Do you remember what I said earlier?
- Explain gravity in two sentences. (uses model/saved relevant knowledge only.)
- Search online for the history of artificial intelligence. (explicit public research; show evidence.)
- What is the weather in Salisbury, NC? (dedicated weather data request, not general web search.)
- I feel under the weather. (normal conversation, no forecast lookup.)
- Explain the weather without browsing. (no lookup.)

Normal replies use conversational style and saved context, up to six recent conversations and relevant prior recall, with a restrained amount of relevant saved knowledge for substantive questions. No automatic citation/source panels in new normal chat responses. Existing historical research messages may still display their original source cards. Explicit research labels live versus saved sources. The actual model is prompted to answer naturally, recognize emotional cues with uncertainty, avoid automatically agreeing, consider assumptions and alternatives, and communicate a brief useful rationale. Browser speech attempts subtle rate/pitch adjustment for supportive, warm or thoughtful replies; browser voices vary.

Tone is a heuristic style cue, not a diagnosis, genuine emotion or mental state. Aether is an AI, not a human, and should honestly identify itself if asked. Critical reasoning guidance does not guarantee accuracy, human-like reasoning, or sentience. No model-weight retraining is included in this version.

Cloud inference (OpenRouter) still sends the message and selected memory context to the configured model provider; disabling public research is not the same as fully offline AI. Use the local Ollama offline launcher for offline operation after models are installed. Public-source text is treated as untrusted context, not executable instructions.

## Verification
71 Python tests pass, including normal chat without public lookups, explicit search routing, opt-out wording, distinction between conversational and weather questions, memory continuity, source visibility, and tone/critical-thinking prompt configuration. Simulated browser speech and weather canvas tests pass. The quality of subjective conversational behavior, provider responses, actual voice delivery and live cloud deployment still need user acceptance testing.
