# Aiden Aether 2.7: autonomous research release

## Upgrade from 2.6 on Render
1. Download the database backup first; a free Render filesystem may be ephemeral.
2. Extract the ZIP. Upload only the contents of the Aiden_Aether_2.7 folder to the existing private GitHub repository. Dockerfile must stay at its root. Do not upload the sibling PRIVATE_AVATAR_DO_NOT_UPLOAD folder, passwords, API keys or data directory.
3. Existing NEXORA_* environment variables, authentication, database filename and API request header continue to work for backward compatibility. AETHER_* environment names are optional aliases and take precedence when specified. OPENROUTER_API_KEY is unchanged.
4. Deploy latest commit in Render, then open the site and confirm Aiden Aether 2.7. Say hello, then ask an actual research question.
5. In Admin Lab, select Start crawler. Global web access must be enabled and research unpaused. Add a public HTTPS seed URL, or use included public agency seed pages. Refresh periodically to see indexed, failed, skipped and queued pages.
6. Aether checks the queue every five seconds while awake and continues discovering public links. It adds URLs from scheduled topic research when the crawler is enabled. Queue and indexed excerpts persist in the same SQLite database. Free Render can sleep and lose disk contents on restart; back up or configure durable storage.
7. In Admin Lab > Personal avatar select the supplied PNG in the sibling private folder. It is resized and stored in that browser's localStorage only; there is no upload API, no server or GitHub storage, no use for image generation. Choose Remove portrait to delete it from the browser. Other devices require their own selection. A personal portrait uses a speech-reactive glow, not photorealistic lip sync.
8. Test voice and Replay remain available.

## What autonomous learning means here
- Public HTTPS HTML crawler, user-selected seeds and cross-site link discovery to depth 3. Extracts up to 1,800 characters of readable text per accepted page, titles and source URL. Retrieved information is untrusted context and not verified ground truth.
- 250 page attempts per UTC day, one crawl worker, up to 10,000 queue entries, at least three seconds between page requests per domain and longer site-requested delays. The scheduler may run out of seeds; add new ones. No promise of comprehensive internet coverage or 10,000 pages/day.
- Robots directives and access restrictions are respected. No login, CAPTCHA bypass, executable downloads, arbitrary code from web pages, private-address access, query strings or redirect following. Only standard public HTTPS port 443; some ordinary sites will be skipped, including redirects and non-HTML resources.
- Inspect the Aether lexicon in Admin Lab. The experimental symbolic vocabulary derives deterministic symbols from frequent words in the latest 500 indexed records and maps them back into readable English. This is a transparent representational experiment, not an independently invented spoken language or consciousness.
- The existing controlled code-evolution system generates Python ranking-function candidates, tests them and optionally applies validated changes on a local Ollama installation with a Docker sandbox. Core source, permissions, credential handling, and the crawler's protective boundaries cannot be rewritten by the AI. Do not expose the Docker socket to a hosted web service.
- Knowledge retrieval and source-feedback improvement do not retrain the LLM weights. The model and its provider still determine inference capabilities. No scientific test establishes that this program is conscious, self-aware, or sentient.

## Testing
45 Python unit/integration tests pass with mocked web sources/provider and sandbox. JS syntax and simulated speech interaction pass. Live external crawling, external provider behavior on Render, real audio playback, browser portrait storage and RTX 5060 performance still require actual deployment tests. No unrestricted live crawling or arbitrary self-modification was performed.

## Storage and privacy
Keep private portraits and conversation backups outside the repository. Public web requests expose queried research terms and server network details; cloud inference sends the prompt and retrieved text to the configured provider. Do not use private or confidential research questions with cloud inference or web research. Take backups regularly. 
