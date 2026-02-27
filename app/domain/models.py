from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

OutputFormat = Literal["markdown", "json", "text"]
MethodCode = Literal["STANDARD", "ENHANCED", "INTELLIGENT", "VISION"]
WorkloadType = Literal["cpu", "gpu"]


@dataclass(slots=True)
class DocumentSource:
    source_id: str
    file_name: str
    content: bytes
    mime_type: str | None


@dataclass(slots=True)
class ProcessingContext:
    request_id: str
    processing_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(slots=True)
class ProcessingTask:
    source: DocumentSource
    method_code: MethodCode
    output_format: OutputFormat
    workload_type: WorkloadType
    request_id: str
    processing_id: str


@dataclass(slots=True)
class FileResult:
    file_name: str
    status: Literal["success", "failure"]
    content: Any
    output_format: OutputFormat
    metadata: dict[str, Any]
    error: str | None = None
