from __future__ import annotations

from threading import RLock

from app.core.config import Settings


class ModelManager:
    """Tracks runtime model readiness state without performing any model initialization."""

    def __init__(self, settings: Settings):
        self._settings = settings
        self._lock = RLock()
        self._loaded: dict[str, bool] = {
            "ENHANCED": False,
            "INTELLIGENT": False,
            "VISION": False,
        }

    def is_model_loaded(self, capability: str) -> bool:
        with self._lock:
            return bool(self._loaded.get(capability, False))

    def get_loaded_models(self) -> dict[str, bool]:
        with self._lock:
            return dict(self._loaded)

    def mark_model_loaded(self, capability: str) -> None:
        if capability not in self._loaded:
            return
        with self._lock:
            self._loaded[capability] = True

    def info_snapshot(self) -> dict:
        with self._lock:
            vision_loaded = self._loaded["VISION"]
            intelligent_loaded = self._loaded["INTELLIGENT"]

        return {
            "intelligent_model": {
                "configured_name": self._settings.intelligent_model_name,
                "loaded": intelligent_loaded,
                "device": self._settings.cuda_device,
            },
            "vision_model": {
                "configured_name": self._settings.vision_model_name,
                "loaded": vision_loaded,
                "mode": "remote",
                "base_url": self._settings.vision_base_url,
            },
        }
