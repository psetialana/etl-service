from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from uuid import uuid4

from app.application.orchestrator import QueueFullError, TaskOrchestrator
from app.core.config import Settings
from app.core.logging import get_logger
from app.domain.models import DocumentSource, FileResult, ProcessingTask
from app.utils.file_utils import is_pdf_or_image

logger = get_logger(__name__)


class ProcessingService:
    def __init__(self, orchestrator: TaskOrchestrator, settings: Settings):
        self.orchestrator = orchestrator
        self.settings = settings

    async def process_documents(
        self,
        sources: list[DocumentSource],
        method_override: str | None,
        output_format: str | None,
        request_id: str | None = None,
    ) -> dict:
        if not sources:
            raise ValueError("No input sources provided")

        request_id = request_id or str(uuid4())
        processing_id = str(uuid4())
        method_code = method_override or self.settings.pipeline_method
        selected_output = output_format or self.settings.default_output_format

        started = time.perf_counter()
        batch_size = self.settings.internal_batch_size
        all_results: list[FileResult] = []

        for i in range(0, len(sources), batch_size):
            batch = sources[i : i + batch_size]
            tasks = [
                self._process_single_source(source, method_code, selected_output, request_id, processing_id)
                for source in batch
            ]
            batch_results = await asyncio.gather(*tasks)
            all_results.extend(batch_results)

        total_ms = int((time.perf_counter() - started) * 1000)
        success_count = sum(1 for r in all_results if r.status == "success")

        return {
            "request_id": request_id,
            "processing_id": processing_id,
            "processed_at": datetime.now(timezone.utc),
            "results": [r.__dict__ for r in all_results],
            "summary": {
                "total_files": len(all_results),
                "success_count": success_count,
                "failure_count": len(all_results) - success_count,
                "total_processing_time_ms": total_ms,
            },
        }

    async def _process_single_source(
        self,
        source: DocumentSource,
        method_code: str,
        output_format: str,
        request_id: str,
        processing_id: str,
    ) -> FileResult:
        force_standard = not is_pdf_or_image(source.file_name)
        selected_method = "STANDARD" if force_standard else method_code
        workload_type = self._resolve_workload_type(source.file_name, selected_method)

        task = ProcessingTask(
            source=source,
            method_code=selected_method,
            output_format=output_format,
            workload_type=workload_type,
            request_id=request_id,
            processing_id=processing_id,
        )

        try:
            payload = await self.orchestrator.submit(task)
            metadata = payload["metadata"] | {
                "processing_timestamp": datetime.now(timezone.utc).isoformat(),
                "service_version": self.settings.app_version,
                "config_snapshot": self._safe_config_snapshot(selected_method, output_format),
            }
            return FileResult(
                file_name=source.file_name,
                status="success",
                content=payload["content"],
                output_format=output_format,
                metadata=metadata,
            )
        except QueueFullError:
            logger.warning("queue_full", request_id=request_id)
            return FileResult(
                file_name=source.file_name,
                status="failure",
                content=None,
                output_format=output_format,
                metadata={
                    "method_code": selected_method,
                    "service_version": self.settings.app_version,
                },
                error="Queue is full; request rejected by backpressure policy",
            )
        except Exception as exc:
            logger.exception("source_processing_failed", file_name=source.file_name, error=str(exc))
            return FileResult(
                file_name=source.file_name,
                status="failure",
                content=None,
                output_format=output_format,
                metadata={
                    "method_code": selected_method,
                    "service_version": self.settings.app_version,
                },
                error=str(exc),
            )

    def _resolve_workload_type(self, filename: str, method_code: str) -> str:
        if not is_pdf_or_image(filename):
            return "cpu"

        if method_code == "STANDARD":
            return "gpu" if self.settings.ocr_engine == "rapidocr" else "cpu"
        if method_code in {"ENHANCED", "INTELLIGENT", "VISION"}:
            return "gpu"
        return "cpu"

    def _safe_config_snapshot(self, method_code: str, output_format: str) -> dict:
        return {
            "method_code": method_code,
            "output_format": output_format,
            "ocr_engine": self.settings.ocr_engine,
            "cuda_device": self.settings.cuda_device,
            "enhanced_model_name": self.settings.enhanced_model_name if method_code == "ENHANCED" else None,
            "intelligent_model_name": self.settings.intelligent_model_name if method_code == "INTELLIGENT" else None,
            "vision_model_name": self.settings.vision_model_name if method_code == "VISION" else None,
            "vision_base_url": self.settings.vision_base_url if method_code == "VISION" else None,
            "max_global_concurrency": self.settings.max_global_concurrency,
            "max_gpu_concurrency": self.settings.max_gpu_concurrency,
            "max_cpu_concurrency": self.settings.max_cpu_concurrency,
            "internal_batch_size": self.settings.internal_batch_size,
        }
