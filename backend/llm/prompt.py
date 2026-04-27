from __future__ import annotations

import json

from jinja2 import Template


def build_user_message(
    question: str,
    chunks: list[dict],  # [{"id": chunk_id, "text": ...}]
    template_str: str,
) -> str:
    template = Template(template_str)
    return template.render(
        question=question,
        chunks_json=json.dumps(chunks, indent=2),
    )
