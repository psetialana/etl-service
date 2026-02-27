from __future__ import annotations

from abc import ABC, abstractmethod
from time import perf_counter

from app.core.config import Settings
from app.domain.models import DocumentSource
from app.utils.renderer import render_content


class PipelineStrategy(ABC):
    method_code: str

    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    @abstractmethod
    def workload_type(self) -> str:
        raise NotImplementedError

    @abstractmethod
    async def extract_text(self, source: DocumentSource) -> str:
        raise NotImplementedError

    async def process(self, source: DocumentSource, output_format: str) -> dict:
        started = perf_counter()
        text = await self.extract_text(source)
        elapsed = int((perf_counter() - started) * 1000)

        return {
            "content": render_content(text, output_format),
            "metadata": {
                "method_code": self.method_code,
                "pipeline_version": self.settings.app_version,
                "model_name": self._model_name(),
                "cuda_device": self._cuda_device(),
                "ocr_engine": self._ocr_engine(),
                "processing_time_ms": elapsed,
            },
        }

    def _model_name(self) -> str | None:
        return None

    def _cuda_device(self) -> str | None:
        return None

    def _ocr_engine(self) -> str | None:
        return None
