# Aiden Aether 3.2 — typo tolerance and synchronized reply reveal

## What's improved
- The original typed message is preserved in conversation history and supplied to the AI model. The persona asks the model to infer intended meaning from misspellings, shorthand and context without making a fuss. The routing layer corrects common command typos (e.g. weahter, waht, teh, forecats, serach) for intent detection.
- Weather geocoding accepts a unique close match to reasonable misspellings, within the requested US state when given. Common lowercase state abbreviations and full state names without commas are recognized. Candidate ranking uses edit distance with adjacent transpositions; ambiguous matches prompt for confirmation rather than inventing coordinates. The US Census backup also attempts a bounded same-state prefix lookup if exact lookup fails. A completely different spelling, unsupported city or unavailable provider may still require clarification.
- The spoken answer now begins with an empty assistant bubble. Where the browser exposes word-boundary events, the previous completed words appear as the next word starts. When the last chunk ends, the full written answer and any map, picture or source panel are displayed. If a browser does not implement word boundaries, completed speech chunks appear instead. If playback is unavailable, an error occurs, a timeout expires, or Stop voice is pressed, the full text appears so you never lose a response. Replay uses the existing voice system. Prior saved messages display as usual without replaying audio on page reload.
- No public research during normal conversation; independent background learning continues unchanged. OpenRouter cloud inference still sends the conversation to the configured model. Real speech timing varies across browsers.

## Cloud upgrade
1. Back up database in Admin Lab first.
2. Extract ZIP. Upload only the contents of Aiden_Aether_3.2 to the existing GitHub repository root; keep PRIVATE_AVATAR_DO_NOT_UPLOAD private.
3. Retain existing environment configuration and API key. Deploy latest commit on Render.
4. Refresh and confirm the header reads 3.2. Use Chrome or Edge if browser speech is unavailable. Click Test voice if needed.
5. Test "waht is teh weahter in Salisburry nc", "helo", and normal misspelled conversation. Check the answered location against your intended city. Ask a longer question and verify text appears as voice progresses. Test Stop voice. Weather data still depends on the live API providers.

## Verification
76 Python tests passed, including edit-distance typo handling, unique same-state candidate match, ambiguous match rejection, typo weather routing, and original text preservation. Simulated JavaScript word-boundary, chunk-end, missing audio, error and stop behavior passed. Existing simulated voice and weather-map tests pass. Real browser timing, actual audible playback, external geocoding, and Render deployment require live validation.
