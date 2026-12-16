FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m nexora && mkdir -p /data && chown nexora:nexora /data
COPY . .
USER nexora
ENV HOST=0.0.0.0 PORT=8000 NEXORA_DATA=/data NEXORA_IMAGES=0
CMD ["python","main.py"]
