# Aiden Aether 3.0 — weather provider recovery

## What changed
A 2.9 screenshot displayed only "Live weather service is unavailable right now" for Salisbury, NC. The old code combined geocoding and forecast errors into a generic response. Without the actual Render logs, the exact upstream failure cannot be confirmed.

3.0 uses the following pathways:
- Open-Meteo location and regional forecast remain the primary service.
- For US city/state lookups, if the primary geocoder fails, the US Census TIGERweb incorporated-place/census-designated-place API supplies city coordinates. City/state match is verified; no hard-coded Salisbury reading.
- If a regional forecast fails with HTTP 400 or an incomplete response, retry a single city point.
- If Open-Meteo forecast is unavailable for a US location, query NOAA/NWS points API and its hourly and daily forecast endpoints. Map shows a single location with actual returned current-hour forecast temperature and chance of precipitation. It does not fabricate nine readings, a Doppler overlay, or station observations.
- Distinguish HTTP errors (e.g. rate limits), timeouts, network failures and invalid JSON. Include provider in the message and log safe diagnostic summaries in Admin Lab. Stale cached past weather isn't relabeled as current.
- No additional paid key needed for the personal-use public services; provider access and quotas can change. NOAA requests use an app-specific User-Agent; optional AETHER_WEATHER_CONTACT environment variable may contain an administrator contact email for the service header.

## Upgrade Render
1. Back up your database first.
2. Extract the ZIP and replace the existing GitHub repository source files with only the contents of Aiden_Aether_3.0. Dockerfile belongs at the root. Do not upload PRIVATE_AVATAR_DO_NOT_UPLOAD.
3. Keep existing provider key and environment settings. Set AETHER_WEB=1 or NEXORA_WEB=1 (AETHER_ alias takes precedence). Do not add a new API key for weather.
4. Render dashboard > existing service > Manual Deploy > Deploy latest commit. Refresh the browser after deployment is live; confirm header 3.0.
5. Ask "what is the weather in Salisbury, NC" and inspect the source printed above the map. Verify city, timestamp, and source.
6. If both providers fail, copy the exact new weather error and look under Admin Lab > recent activity for provider details. Do not share API credentials or private settings.
7. Weather tab uses the same service. The NWS backup is US-only; international primary-provider failures still require a functioning provider or retry.

## Test status
64 Python tests passed, including mock failure of both Open-Meteo endpoints for Salisbury NC followed by Census geocoding and NOAA forecast. The mock values in the tests are fictional. Node voice and map simulation tests pass. Actual external API calls from Render, current weather values, browser rendering and audio remain unverified.
Official docs: https://www.weather.gov/documentation/services-web-api ; https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Places_CouSub_ConCity_SubMCD/MapServer ; https://open-meteo.com/en/docs
