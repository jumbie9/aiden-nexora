# Aiden Aether 2.8: live weather
This adds a dedicated direct weather lookup rather than asking the text model to invent a forecast from general research. It works with OpenRouter or local Ollama, and does not require a second API key. Weather uses the Open-Meteo personal/noncommercial public API; availability and usage terms apply.

## Cloud upgrade
1. Download database backup in Admin Lab before changing code.
2. Extract ZIP and upload only the contents of Aiden_Aether_2.8 into the existing GitHub project root, replacing previous source files. Do not upload PRIVATE_AVATAR_DO_NOT_UPLOAD.
3. Deploy latest commit on Render. Keep previous environment variables. Ensure NEXORA_WEB=1 (or AETHER_WEB=1; alias takes precedence).
4. Open Aiden Aether 2.8. Type "What is the weather in Concord, NC?" in chat. For ambiguous locations include the state or country, separated by a comma. If the location is omitted the assistant asks for a city; it does not infer your address.
5. A current summary and dashboard should appear inline. The existing automatic voice system reads the summary. The separate Weather tab offers a city search as well.
6. The map displays nine regional modeled conditions (temperature or precipitation) using the OpenStreetMap basemap. Select Temperature or Precipitation. The center marker is outlined. The values are not live Doppler echoes; for U.S. radar click the official NOAA/NWS live radar link.
7. Latest visible weather card refreshes every ten minutes while the browser is visible; manual Refresh weather also works, subject to a three-minute request cache. Model time and retrieval time are labeled. No invented data if API fails; failed refresh keeps prior data with a warning. Older chat history retains the text summary, not a historical interactive card.
8. If the personalized avatar is no longer visible, use Admin Lab > Personal avatar and the private portrait included separately. Do not upload it to GitHub.

## Data and privacy
Only the extracted city string is sent to Open-Meteo geocoding, then geographic coordinates to forecast. The basemap is loaded by the browser directly from OpenStreetMap. Live weather is disabled when global network research is disabled. No precise browser location is collected. Current conditions are weather model estimates, not necessarily station measurements. Forecasts can be wrong; refer to your official weather service for warnings and safety decisions.

## Documentation
https://open-meteo.com/en/docs
https://open-meteo.com/en/docs/geocoding-api
https://operations.osmfoundation.org/policies/tiles/
https://radar.weather.gov/

## Verification
52 automated Python tests pass, including simulated geocoding, forecast, caching, ambiguity, routing and provider failure. JavaScript syntax, simulated speech and simulated canvas projection tests pass. External API requests, actual tile rendering in a browser, and voice playback on your Render deployment are not verified here.
