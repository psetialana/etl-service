from __future__ import annotations

from urllib.parse import urlparse

import httpx

from app.domain.models import DocumentSource


class URLFetchError(Exception):
    pass


async def fetch_url_as_source(url: str, source_id: str, max_download_bytes: int, timeout_seconds: int) -> DocumentSource:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise URLFetchError(f"Unsupported URL scheme for {url}")

    filename = parsed.path.split("/")[-1] or f"source-{source_id}"

    limits = httpx.Limits(max_keepalive_connections=10, max_connections=50)
    timeout = httpx.Timeout(timeout_seconds)

    async with httpx.AsyncClient(timeout=timeout, limits=limits, follow_redirects=True) as client:
        response = await client.get(url)
        response.raise_for_status()
        content = response.content

    if len(content) > max_download_bytes:
        raise URLFetchError(f"Payload too large for {url}")

    return DocumentSource(
        source_id=source_id,
        file_name=filename,
        content=content,
        mime_type=response.headers.get("content-type"),
    )
