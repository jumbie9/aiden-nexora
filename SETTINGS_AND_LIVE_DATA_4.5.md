# Aiden Aether 4.5 — Settings and current information

## Upgrade on Render

1. Back up your current knowledge and images using Admin Lab's export (or /api/export while signed in). Save the ZIP somewhere private; cloud ephemeral storage can disappear during redeploy.
2. Extract the 4.5 GitHub-ready ZIP on your computer. Upload its contents, not the outer ZIP or enclosing folder, into the root of the main branch of jumbie9/aidens-atlas-cloud. Replace matching files and preserve your private configuration outside Git. Commit as "Aiden Aether 4.5 Settings and Live Data".
3. In Render, check your service's Settings > Build source is that repository, main branch, blank root directory, ./Dockerfile and . build context. Keep existing secret environment variables, including your admin password and OpenRouter key.
4. Existing ALPHA_VANTAGE_API_KEY can stay unchanged. For broad web search, add BRAVE_SEARCH_API_KEY and NEXORA_BRAVE_SEARCH=1 only if you have a Brave Search API key and accept its usage terms/costs. Do not put keys in GitHub, chat, or screenshots. Public web access must be enabled (AETHER_WEB=1 (or NEXORA_WEB=1 if the AETHER variable is absent)), and research must not be paused.
5. Deploy latest commit (or enable auto-deploy). Check /healthz for version 4.5 and the cloud profile. Sign in to the app and see Settings beside Admin Lab.
6. Restore your exported data if needed. A restored database can contain older preferences; check Settings afterwards.

## Recommended settings

- Live information > Public web lookup: Automatic for current questions (default). For broader public factual lookups choose Every public factual question. This is heuristic routing, not perfect intent classification. It may use more provider quota.
- Require current evidence: On. For recognized time-sensitive general questions, if broad fresh retrieval is unavailable, Aiden reports failure instead of presenting training knowledge as current. Retrieved snippets can still be inaccurate or stale; dates and sources matter.
- Stock quote feed: Latest available daily quote is the default for standard Alpha Vantage keys. Choose Real-time US (entitled) only if your provider account supports it; 15-minute delayed also requires entitlement. The configured request mode is not proof of an entitlement or a live trade. Alpha Vantage GLOBAL_QUOTE supplies a trading date rather than a precise trade timestamp. When exchanges are closed, the most recent quote can be from the preceding trading session. A real-time request never silently downgrades.
- Refresh weather: On, bypassing Aiden's three-minute cache. Data is still a provider observation or model estimate with its own timestamp and update frequency.
- Conversation: automatic speech on, reveal as spoken. Switch off speech or show full replies immediately if desired.
- Learning & memory: recall switch controls injecting earlier conversation and saved notes into model context; it does not delete records or disable explicit memory commands. Admin Lab controls background research separately.
- Connections: configuration status, not proof that external providers are reachable or that requests are entitled.
- Click Save settings. Preferences are stored in the app SQLite database. Ephemeral Render instances may lose them after a restart.

## Test prompts

Hello; Stock price NVDA; Real-time stock price NVDA; Latest headlines; What is the current weather in Salisbury, NC?; What are the latest technology news headlines?; Calculate 15% of 200.

Expect no lookup for the greeting or arithmetic. Explicit live stock requests need the selected real-time feed and subscription. Check source dates, not only the time retrieval was performed. If provider configuration or entitlement fails, expect a clear error, not an invented price. No subscription is purchased by this release.

## Home use and privacy

All settings work with the same source under the home/native launchers. Use existing START_HERE.md for installation and local inference. Offline chat mode stops automatic and explicit public chat lookups, including chat weather; direct weather refresh actions, cloud model inference, and background learning are separate controls. For complete offline operation use the existing offline launcher / disable network services, local models and pause research. Never expose an unauthenticated local server publicly. The broad-search and stock keys are server environment variables, not fields in Settings.
