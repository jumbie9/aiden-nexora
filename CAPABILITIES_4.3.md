# Aiden Aether 4.3 — Connected tools and truthful awareness

This upgrade is based on the deployed 4.2 source. It preserves voice, avatar, chat, weather maps, memory, gallery, background research, export and native install paths. The application reports its configured capabilities directly instead of depending on an underlying chatbot's generic self-description.

## Upgrade the correct repository
1. Sign in to your existing Aiden site and download /api/export (private ZIP) and /api/backup (SQLite). Save privately. Free Render storage is temporary and may disappear during deployment.
2. Extract this ZIP into a NEW folder. The repository files are at the root. Upload all contents to **jumbie9/aidens-atlas-cloud** (the repository you connected to Render), not the older aiden-nexora repository. Never upload data, backups, the avatar photo or secrets. Review changes and confirm main.py, nexora/, Dockerfile and static/ are all updated. Keep your previous commit for rollback.
3. Keep the working Render environment configuration, including AETHER_PROFILE=cloud, AETHER_PROVIDER=openrouter, AETHER_MODEL, AETHER_PASSWORD and OPENROUTER_API_KEY. Keep AETHER_WEB=1 to enable public API calls. If research is paused, resume in Admin Lab. Keep AETHER_BACKGROUND_RESEARCH=1 if you want independent discovery as long as the instance is awake.
4. In Render, verify source jumbie9/aidens-atlas-cloud, branch main, root blank, Dockerfile ./Dockerfile. Deploy the latest commit. Check https://aiden-nexora.onrender.com/healthz for version 4.3 and profile cloud.
5. Open the site normally, log in and verify the Admin Lab deployment and tool status. No extra provider keys are required for numeric tools, explicit notes, basic Wikipedia/arXiv research, BBC headlines or weather.

## Try these exact requests
- What are your limitations? — direct app-generated status, not a generic model answer.
- Remember my hobby is painting — saves explicit key/value into SQLite (not neural weights).
- What is my hobby? — exact saved-note lookup, no model inference.
- Show my saved memories — lists explicit notes.
- Forget my hobby — deletes explicit note only; older conversation transcripts and backups can still contain it.
- Calculate 15% of 200 — exact numerical result 30.
- Run Python: print(12 * 7) — bounded arithmetic interpreter, not arbitrary Python execution.
- Run Python: followed by lines a=7, b=3, print(a/b) — exact fraction and approximate decimal.
- Latest headlines — requests the BBC public RSS feed; actual returned headline links and publication timestamps. Requires provider availability; it is a summary of one feed, not exhaustive news.
- Stock price AAPL — retrieves a dated Alpha Vantage quote if configured.
- Search online for advancements in quantum computing — existing Wikipedia/arXiv research plus optional general web search if configured.
- What is the weather in Salisbury, NC? — existing weather/map provider.
- Explain the causes of inflation — normal chat, not an automatic web lookup.

## Optional external API keys
In Render > Environment add these only if desired, never commit keys or send them in chat.
- ALPHA_VANTAGE_API_KEY: create an account/key at https://www.alphavantage.co/support/#api-key. GLOBAL_QUOTE returns the last available price with latest trading date; it is not necessarily live and free/premium plans have different quotas and entitlements. The response is not investment guidance.
- BRAVE_SEARCH_API_KEY: obtain from https://api-dashboard.search.brave.com/ and set AETHER_BRAVE_SEARCH=1 to opt in to metered general search. This sends the explicit research query to Brave; usage may cost credits. It adds general search snippets alongside existing research only when asked. It does not run in background discovery. It is off by default; don't enter private information as a search query.
- Stock and headlines are read-only fixed provider calls. There is no unrestricted external API access, private-account login, autonomous transactions or arbitrary network execution. A configured key is not proof of provider connectivity. Failures are shown rather than fabricated.

## Memory, computation and safety
Saved notes persist across browser sessions while the database survives. The DB also retains chat history and relevant recall; notes are included in backups. Free Render instances can lose filesystem data on restart/redeploy. For durable cloud storage provision an actual persistent disk at /data (typically paid); set AETHER_STORAGE_MODE=persistent only after mounting it. At home the same files remain on your drive. Do not store credentials or sensitive identifiers in chat; chat history is recorded and relevant context may be sent to the selected cloud model.
Numeric code uses a bounded AST interpreter with exact fractions, not eval or exec. It supports arithmetic, simple variables and print(expression). Imports, filesystem, arbitrary calls, loops and processes are not supported in either mode. The pre-existing local ranking sandbox remains separately available with Docker for testing approved ranking changes. Arbitrary generated code execution is not added to the public cloud server.
Aiden still uses an AI model that can make mistakes. Its persona encourages checking assumptions, reasoning, citing actual sources and admitting uncertainty; direct math and data tools reduce specific errors but do not guarantee perfect facts or logic. Emotional style is simulated, not real sentience. Independent topic discovery gathers knowledge; it does not retrain model weights.
