from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)

    app_name: str = "document-processing-service"
    app_env: str = "production"
    app_version: str = "1.0.0"
    log_level: str = "INFO"

    host: str = "0.0.0.0"
    port: int = 8000

    pipeline_method: Literal["STANDARD", "ENHANCED", "INTELLIGENT", "VISION"] = Field(
        default="STANDARD",
        validation_alias=AliasChoices("PIPELINE_METHOD", "DEFAULT_PIPELINE_METHOD"),
    )
    allowed_pipeline_methods: str = Field(
        default="STANDARD,ENHANCED,INTELLIGENT,VISION",
        validation_alias=AliasChoices("ALLOWED_PIPELINE_METHODS"),
    )
    cuda_device: str = "0"
    ocr_engine: Literal["tesseract", "rapidocr"] = "tesseract"
    enhanced_model_name: str = "ibm-granite/granite-docling-258M"
    intelligent_model_name: str = "Qwen/Qwen2.5-7B-Instruct-AWQ"
    vision_model_name: str = "Qwen/Qwen3-VL-30B-A3B-Instruct"
    vision_base_url: str = "http://vllm:8000"

    max_global_concurrency: int = Field(default=8, ge=1, le=256)
    max_gpu_concurrency: int = Field(default=1, ge=1, le=32)
    max_cpu_concurrency: int = Field(default=4, ge=1, le=256)
    max_queue_size: int = Field(default=200, ge=1, le=10000)
    internal_batch_size: int = Field(default=8, ge=1, le=256)

    default_output_format: Literal["markdown", "json", "text"] = "markdown"
    request_timeout_seconds: int = Field(default=300, ge=5, le=3600)
    max_download_bytes: int = Field(default=20_000_000, ge=1024)

    @property
    def allowed_pipeline_method_set(self) -> set[str]:
        return {item.strip() for item in self.allowed_pipeline_methods.split(",") if item.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
