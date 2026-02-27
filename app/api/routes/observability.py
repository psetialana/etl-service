from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter(tags=["observability"])


@router.get("/info")
async def info(request: Request):
    settings = request.app.state.settings
    model_manager = request.app.state.model_manager
    started_at: datetime = request.app.state.started_at

    uptime_seconds = int((datetime.now(timezone.utc) - started_at).total_seconds())

    return {
        "service_name": settings.app_name,
        "service_version": settings.app_version,
        "default_capability": settings.pipeline_method,
        "allowed_capabilities": sorted(settings.allowed_pipeline_method_set),
        "concurrency": {
            "max_global_concurrency": settings.max_global_concurrency,
            "max_gpu_concurrency": settings.max_gpu_concurrency,
            "max_cpu_concurrency": settings.max_cpu_concurrency,
            "internal_batch_size": settings.internal_batch_size,
            "max_queue_size": settings.max_queue_size,
        },
        "models": model_manager.info_snapshot(),
        "uptime_seconds": uptime_seconds,
    }


@router.get("/health")
async def health(request: Request):
    settings = request.app.state.settings
    orchestrator = request.app.state.orchestrator
    model_manager = request.app.state.model_manager

    queue_size = orchestrator.queue_size
    max_queue_size = settings.max_queue_size
    queue_ratio = (queue_size / max_queue_size) if max_queue_size else 1.0

    current_gpu_tasks = orchestrator.current_gpu_tasks
    current_cpu_tasks = orchestrator.current_cpu_tasks

    gpu_healthy = current_gpu_tasks <= settings.max_gpu_concurrency
    cpu_healthy = current_cpu_tasks <= settings.max_cpu_concurrency
    queue_healthy = queue_size < max_queue_size

    intelligent_loaded = model_manager.is_model_loaded("INTELLIGENT")
    vision_loaded = model_manager.is_model_loaded("VISION")

    default_model_missing = (
        (settings.pipeline_method == "INTELLIGENT" and not intelligent_loaded)
        or (settings.pipeline_method == "VISION" and not vision_loaded)
    )

    status = "ok"
    if not orchestrator.is_accepting_tasks or queue_size >= max_queue_size:
        status = "unavailable"
    elif queue_ratio >= 0.8 or current_gpu_tasks >= settings.max_gpu_concurrency or default_model_missing:
        status = "degraded"

    payload = {
        "status": status,
        "checks": {
            "queue_status": {
                "current_queue_size": queue_size,
                "max_queue_size": max_queue_size,
                "healthy": queue_healthy,
            },
            "gpu_status": {
                "gpu_concurrency_limit": settings.max_gpu_concurrency,
                "current_gpu_tasks": current_gpu_tasks,
                "healthy": gpu_healthy,
            },
            "cpu_status": {
                "cpu_concurrency_limit": settings.max_cpu_concurrency,
                "current_cpu_tasks": current_cpu_tasks,
                "healthy": cpu_healthy,
            },
            "models": {
                "intelligent_model_loaded": intelligent_loaded,
                "vision_model_loaded": vision_loaded,
            },
        },
    }
    return JSONResponse(status_code=503 if status == "unavailable" else 200, content=payload)
