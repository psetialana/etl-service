# Document Processing Service

Production-oriented FastAPI service for multi-format document extraction with configurable pipeline strategies and strict internal concurrency controls.

## Features

- Clean modular architecture (API, application, domain, pipeline strategy, adapters).
- Supports upload files and URLs in one endpoint.
- Supported formats: PDF, DOCX, PPTX, XLSX, CSV, TXT, images (PNG/JPG/JPEG/BMP/TIFF/WEBP).
- Pipeline strategy/factory with abstract method codes (`STANDARD`-`VISION`).
- Mandatory stability controls:
  - Global bounded queue
  - Fixed worker pool
  - Global semaphore
  - Separate GPU/CPU semaphores
  - Per-request internal batching
  - Backpressure when queue is full
- Structured JSON logging.
- Environment-based configuration.

## Project Structure

```text
.
├── app
│   ├── api/routes/process.py
│   ├── application/{orchestrator.py,service.py}
│   ├── core/{config.py,logging.py}
│   ├── domain/models.py
│   ├── pipelines/{base.py,factory.py,strategies.py}
│   ├── adapters/{text_extractors.py,ocr_adapters.py,model_adapters.py}
│   ├── schemas/api.py
│   ├── utils/{file_utils.py,renderer.py,url_fetcher.py}
│   └── main.py
├── docker/entrypoint.sh
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── .env.example
```

## Configuration

Copy `.env.example` to `.env` and adjust values.

Required runtime controls:

- `DEFAULT_PIPELINE_METHOD`
- `ALLOWED_PIPELINE_METHODS`
- `CUDA_DEVICE`
- `OCR_ENGINE`
- `ENHANCED_MODEL_NAME`
- `INTELLIGENT_MODEL_NAME`
- `VISION_MODEL_NAME`
- `VISION_BASE_URL`
- `MAX_GLOBAL_CONCURRENCY`
- `MAX_GPU_CONCURRENCY`
- `MAX_CPU_CONCURRENCY`
- `MAX_QUEUE_SIZE`
- `INTERNAL_BATCH_SIZE`
- `DEFAULT_OUTPUT_FORMAT`

## API

### Interactive Documentation

- Scalar docs: `GET /docs`
- OpenAPI schema: `GET /openapi.json`

### `POST /process`

Accepts multipart form-data:

- `files`: multiple uploaded files
- `urls`: repeated URL form fields
- `pipeline_override`: optional (`STANDARD|ENHANCED|INTELLIGENT|VISION`)
- `output_format`: optional (`markdown|json|text`)

### Example request

```bash
curl -X POST http://localhost:8000/process \
  -F "files=@./sample.pdf" \
  -F "files=@./sample.csv" \
  -F "urls=https://example.com/test.png" \
  -F "pipeline_override=ENHANCED" \
  -F "output_format=markdown"
```

### Example response

```json
{
  "request_id": "a4f3293b-b3d7-4ed6-b4a4-06fbcba1cf2c",
  "processing_id": "0d11d9bd-e0e4-4a88-85d9-d48a4d22ecf6",
  "processed_at": "2026-02-27T10:00:00.000000+00:00",
  "results": [
    {
      "file_name": "sample.pdf",
      "status": "success",
      "content": "## Extracted Content\\n\\n...",
      "output_format": "markdown",
      "metadata": {
        "method_code": "ENHANCED",
        "pipeline_version": "1.0.0",
        "model_name": "ibm-granite/granite-docling-258M",
        "cuda_device": "0",
        "ocr_engine": null,
        "processing_time_ms": 1200,
        "processing_timestamp": "2026-02-27T10:00:01.200000+00:00",
        "service_version": "1.0.0",
        "config_snapshot": {
          "method_code": "ENHANCED",
          "output_format": "markdown",
          "ocr_engine": "tesseract",
          "cuda_device": "0",
          "enhanced_model_name": "ibm-granite/granite-docling-258M",
          "intelligent_model_name": null,
          "vision_model_name": null,
          "vision_base_url": null,
          "max_global_concurrency": 8,
          "max_gpu_concurrency": 1,
          "max_cpu_concurrency": 4,
          "internal_batch_size": 8
        }
      },
      "error": null
    }
  ],
  "summary": {
    "total_files": 3,
    "success_count": 2,
    "failure_count": 1,
    "total_processing_time_ms": 54231
  }
}
```

## OOM/GPU-Safety Design

- Requests never spawn unbounded async extraction tasks.
- Files are split into `INTERNAL_BATCH_SIZE` chunks.
- Each file is submitted to a global bounded queue (`MAX_QUEUE_SIZE`).
- Fixed worker pool (`MAX_GLOBAL_CONCURRENCY`) drains queue.
- Worker execution is additionally gated by:
  - `MAX_GPU_CONCURRENCY` semaphore for GPU workloads
  - `MAX_CPU_CONCURRENCY` semaphore for CPU workloads
- When queue is full, backpressure returns failure for affected items (graceful overload behavior).

This prevents 4x32 request bursts from executing all 128 files at once and avoids GPU memory collisions.

## Run

### Local

```bash
python3 -m venv .venv
source .venv/bin/activate
uv sync --no-dev
cp .env.example .env
uvicorn app.main:app --reload
```

### Docker (CPU default)

```bash
docker build -t etl-service:latest .
docker run --rm -p 8000:8000 --env-file .env etl-service:latest
```

### Docker (GPU build/runtime)

```bash
docker build --build-arg BASE_IMAGE=nvidia/cuda:12.4.1-runtime-ubuntu22.04 -t etl-service:gpu .
docker run --rm --gpus all -p 8000:8000 --env-file .env etl-service:gpu
```

### Docker Compose

```bash
docker compose up --build etl-service
```
