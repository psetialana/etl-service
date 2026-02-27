from __future__ import annotations

import httpx


class ModelInferenceError(Exception):
    pass


class LocalLLMAdapter:
    def __init__(self, model_name: str, cuda_device: str):
        self.model_name = model_name
        self.cuda_device = cuda_device

    async def infer(self, prompt: str) -> str:
        # Placeholder for local GPU inference engine integration.
        return prompt


class RemoteVLMAdapter:
    def __init__(self, base_url: str, model_name: str):
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name

    async def infer(self, prompt: str) -> str:
        payload = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
        }
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(f"{self.base_url}/v1/chat/completions", json=payload)
            response.raise_for_status()
            data = response.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ModelInferenceError("Invalid VLM response payload") from exc
