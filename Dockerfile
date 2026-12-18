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
ENV AETHER_IMAGES=0 AETHER_BACKGROUND_RESEARCH=0 AETHER_STORAGE_MODE=ephemeral
CMD ["python","main.py"]
