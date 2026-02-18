FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends git build-essential && rm -rf /var/lib/apt/lists/*

# Install vLLM; for GPU support you may need to install a matching torch wheel in a custom image
RUN pip install --no-cache-dir vllm

# expose model directory and logs
VOLUME ["/models"]

EXPOSE 80

CMD ["sh", "-c", "vllm serve --host 0.0.0.0 --port 80 --model ${MODEL_ID}"]
