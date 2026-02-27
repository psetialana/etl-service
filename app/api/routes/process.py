from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, UploadFile

from app.domain.models import DocumentSource
from app.utils.url_fetcher import URLFetchError, fetch_url_as_source

router = APIRouter(tags=["processing"])

ALLOWED_FORMATS = {"markdown", "json", "text"}


@router.post("/process")
async def process_documents(request: Request):
    settings = request.app.state.settings
    processing_service = request.app.state.processing_service

    files: list[UploadFile] = []
    urls: list[str] = []
    pipeline_override: str | None = None
    output_format: str | None = None

    content_type = request.headers.get("content-type", "")

    if "application/json" in content_type:
        payload = await request.json()
        urls = payload.get("urls") or []
        pipeline_override = payload.get("pipeline_override")
        output_format = payload.get("output_format")
    else:
        form = await request.form()
        pipeline_override = form.get("pipeline_override")
        output_format = form.get("output_format")

        raw_urls = form.getlist("urls")
        urls = [str(url) for url in raw_urls if str(url).strip()]

        for entry in form.getlist("files"):
            if isinstance(entry, UploadFile):
                files.append(entry)

    if not files and not urls:
        raise HTTPException(status_code=422, detail="Provide at least one file or URL")

    if pipeline_override and pipeline_override not in settings.allowed_pipeline_method_set:
        raise HTTPException(status_code=422, detail=f"Invalid pipeline_override: {pipeline_override}")

    if output_format and output_format not in ALLOWED_FORMATS:
        raise HTTPException(status_code=422, detail=f"Invalid output_format: {output_format}")

    sources: list[DocumentSource] = []
    prefailed_results: list[dict] = []
    sequence = 0

    for file in files:
        sequence += 1
        content = await file.read()
        sources.append(
            DocumentSource(
                source_id=f"upload-{sequence}",
                file_name=file.filename or f"upload-{sequence}",
                content=content,
                mime_type=file.content_type,
            )
        )

    for url in urls:
        sequence += 1
        try:
            source = await fetch_url_as_source(
                url=url,
                source_id=f"url-{sequence}",
                max_download_bytes=settings.max_download_bytes,
                timeout_seconds=settings.request_timeout_seconds,
            )
            sources.append(source)
        except URLFetchError as exc:
            request.app.state.logger.warning("url_fetch_failed", url=url, error=str(exc))
            prefailed_results.append(
                {
                    "file_name": url,
                    "status": "failure",
                    "content": None,
                    "output_format": output_format or settings.default_output_format,
                    "metadata": {
                        "method_code": pipeline_override or settings.pipeline_method,
                        "service_version": settings.app_version,
                        "processing_timestamp": datetime.now(timezone.utc).isoformat(),
                    },
                    "error": str(exc),
                }
            )

    if not sources and prefailed_results:
        now = datetime.now(timezone.utc)
        return {
            "request_id": str(uuid4()),
            "processing_id": str(uuid4()),
            "processed_at": now,
            "results": prefailed_results,
            "summary": {
                "total_files": len(prefailed_results),
                "success_count": 0,
                "failure_count": len(prefailed_results),
                "total_processing_time_ms": 0,
            },
        }

    response = await processing_service.process_documents(
        sources=sources,
        method_override=pipeline_override,
        output_format=output_format,
        request_id=str(uuid4()),
    )

    if prefailed_results:
        response["results"].extend(prefailed_results)
        response["summary"]["total_files"] += len(prefailed_results)
        response["summary"]["failure_count"] += len(prefailed_results)

    return response

