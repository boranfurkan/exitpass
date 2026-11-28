# ExitPass web app as a container (e.g. Google Cloud Run).
# Runs one always-on instance: agent runs live in memory and keep going between requests.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 PORT=8080 \
    EXITPASS_PUBLIC=1 EXITPASS_MAX_RUNS=10

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY exitpass ./exitpass
COPY README.md LICENSE ./

# Secrets (HAI_API_KEY, optional ELEVENLABS_API_KEY) come from the platform's environment, never the image.
EXPOSE 8080
CMD ["python", "-m", "exitpass.server"]
