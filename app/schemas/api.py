from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ProcessResponseItem(BaseModel):
    file_name: str
    status: Literal["success", "failure"]
    content: Any = None
    output_format: Literal["markdown", "json", "text"]
    metadata: dict[str, Any]
    error: str | None = None


class ProcessSummary(BaseModel):
    total_files: int
    success_count: int
    failure_count: int
    total_processing_time_ms: int


class ProcessResponse(BaseModel):
    request_id: str
    processing_id: str
    processed_at: datetime
    results: list[ProcessResponseItem]
    summary: ProcessSummary


class ServiceHealth(BaseModel):
    status: str = "ok"
    service: str
    version: str
    queue_size: int = Field(default=0)
