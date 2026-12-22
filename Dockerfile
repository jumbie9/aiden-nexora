FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m aiden && mkdir -p /data && chown aiden:aiden /data
COPY main.py portable_ops.py ./
COPY nexora/ nexora/
COPY static/ static/
COPY tools/ tools/
RUN python -m compileall -q main.py nexora portable_ops.py
USER aiden
ENV HOST=0.0.0.0 PORT=8000 AETHER_PROFILE=cloud NEXORA_DATA=/data
ENV AETHER_IMAGES=0 AETHER_BACKGROUND_RESEARCH=1 AETHER_STORAGE_MODE=ephemeral
# Syntax compilation alone cannot detect missing imported modules.
# Use isolated dummy configuration; never require real deployment credentials at build time.
RUN set -eu; test_data="$(mktemp -d)"; trap 'rm -rf "$test_data"' EXIT; \
    AETHER_DATA="$test_data" AETHER_PASSWORD=build-test-only AETHER_WEB=0 \
    AETHER_BACKGROUND_RESEARCH=0 python -c "from main import app, validate_frontend_assets; from nexora import store; validate_frontend_assets(); store.init(); assert app.title"
CMD ["python","main.py"]
