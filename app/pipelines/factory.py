from __future__ import annotations

from app.core.config import Settings
from app.pipelines.base import PipelineStrategy
from app.pipelines.strategies import (
    MethodAPipeline,
    MethodBPipeline,
    MethodCPipeline,
    MethodDPipeline,
    StandardDocPipeline,
)


class PipelineFactory:
    def __init__(self, settings: Settings):
        self.settings = settings

    def build_for(self, method_code: str, force_standard: bool = False) -> PipelineStrategy:
        if force_standard:
            return StandardDocPipeline(self.settings)

        builders: dict[str, type[PipelineStrategy]] = {
            "STANDARD": MethodAPipeline,
            "ENHANCED": MethodBPipeline,
            "INTELLIGENT": MethodCPipeline,
            "VISION": MethodDPipeline,
        }
        strategy = builders.get(method_code)
        if strategy is None:
            raise ValueError(f"Unsupported method code: {method_code}")
        return strategy(self.settings)
