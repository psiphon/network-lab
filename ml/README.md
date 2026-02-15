# ML model installation

This document describes installing and placing local LLM models for the `ml-llm` service.

1. Prepare NVIDIA drivers and `nvidia-container-toolkit` (see `scripts/bootstrap.sh`).
2. Download a compatible model (example: a GGUF model) and place under `models/`.

Example (pseudo steps):

# ML model installation

This document explains how to place models for the `ml-llm` container and validate the runtime.

## Prerequisites

- Host with NVIDIA GPU and `nvidia-container-toolkit` installed (the project's bootstrap script attempts to configure this).
- Docker and `docker-compose`.
- Enough disk space for model weights.
- (Optional) Hugging Face account and API token for gated models.

## Model placement

The `ml-llm` container mounts the host `./models` directory into `/models` inside the container. Each model should live in its own subdirectory, for example:

```
models/
	└─ my-model-id/
			├─ config.json
			├─ tokenizer.json
			└─ pytorch_model-00001-of-00002.bin
```

Use the included helper script to download a model from Hugging Face:

```bash
# one-time dependency
python -m pip install --user huggingface-hub

# download into ./models/<repo-id>
HF_TOKEN=your_token python scripts/download_model.py --repo-id <repo-id> --dest models
```

### Notes on model selection

- Choose a model compatible with the runtime you intend to use (text-generation-inference, GGML-based runtimes, etc.). Some runtimes require converted formats.
- Respect model licenses and access rules; do not commit model weights to source control.

## Starting the container

After placing models under `./models`, start the container (or full stack):

```bash
docker-compose up -d ml-llm
```

## Validate `/generate` endpoint

Use the provided validator to exercise the `/generate` endpoint and confirm the server responds:

```bash
python scripts/validate_ml_endpoint.py --url http://127.0.0.1:8001/generate
```

If your runtime expects a different endpoint (e.g., `/v1/generate`) pass `--url` accordingly.

If the runtime fails to find a model, check the container logs and ensure `./models/<model-id>` contains the expected files.
