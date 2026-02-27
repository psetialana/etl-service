from typing import Any


def render_content(raw_text: str, output_format: str) -> Any:
    if output_format == "json":
        return {"text": raw_text}
    if output_format == "text":
        return raw_text

    escaped = raw_text.replace("\r\n", "\n")
    return f"## Extracted Content\n\n{escaped}" if escaped else ""
