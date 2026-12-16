# Aiden Aether 2.9 — independent topic learning

Aether's scheduled research now chooses its own subjects. No topic list, user prompt or AI inference is required for the discovery cycle.

## Upgrade existing cloud deployment
1. Download the existing database backup before redeployment.
2. Extract the ZIP and update the existing private GitHub repository using only the contents of Aiden_Aether_2.9 (Dockerfile belongs at repository root). Keep the PRIVATE_AVATAR_DO_NOT_UPLOAD sibling folder private.
3. Keep your current Render Environment configuration and API key. AETHER_WEB=1 or NEXORA_WEB=1 enables internet access; if both are present AETHER_WEB takes precedence. Existing database and older NEXORA_ settings remain compatible.
4. Deploy latest commit and confirm the site header reads 2.9.
5. Open Admin Lab > Independent learning. The worker runs automatically on startup, then every 900 seconds by default. No background subject textbox is required. The separate global Pause research button and independent-learning Pause control can stop new research cycles. An in-progress network fetch may finish.
6. Check the recent investigated subjects, origin, result and number of retrieved evidence records. Use Run next cycle for immediate testing if desired (no topic entry).
7. To change frequency set AETHER_RESEARCH_SECONDS=300, for example. Minimum 60 seconds. Respect provider rate limits and don't run multiple crawlers in parallel. A sleeping Render free service cannot learn until it wakes; persistent disk or backups are needed to retain knowledge reliably across restarts.
8. The public web crawler has its own Start crawler control; if enabled, newly discovered source URLs are enqueued automatically and the crawler follows allowed public links. Existing crawler preferences are preserved.

## How Aether chooses subjects
- Discover random public main-namespace article titles using the MediaWiki Random API (up to 12 per request), then periodically discover additional articles.
- Build candidates from the titles of the indexed public-source library and related search results. Do not mine private conversation history as autonomous subjects.
- Use persistent deduplication and prefer unfamiliar topics with lower library coverage and lower similarity to recently attempted subjects.
- Research the selected topic using Wikipedia and arXiv. Retrieve a short direct Wikipedia article introduction when available, and store accepted source excerpts, titles and provenance in the existing library.
- Record attempted topics and learned/no-sources results in SQLite. Unattempted candidates remain queued; previously attempted titles are not repeatedly selected. Queue size is bounded at 5,000 unattempted subjects.
- If external discovery and the existing public library produce no candidates, a small built-in fallback vocabulary allows automatic first attempts. This is not a required user-provided list.
- Retrieved evidence is untrusted text, not instructions or verified truth. Learning is accumulation and retrieval of source records. The number of source records does not imply that model weights have changed or facts have been independently corroborated.
- The existing code-evolution system remains separately controlled and limited to the ranking module. Autonomous topic discovery does not execute instructions in articles or modify core code.

## Testing
58 Python tests passed, including six independent-learning tests: automatic selection with an empty manual topic list, deduplication, public discovery parameters, article excerpts, paused network behavior, and authenticated status/control routes. Simulated voice and weather-map tests pass. Live discovery API, public crawl, real browser/audio, Render, and local GPU are not tested in this environment. Autonomy does not establish consciousness.

MediaWiki Random API: https://www.mediawiki.org/wiki/API:Random
