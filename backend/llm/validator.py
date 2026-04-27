from __future__ import annotations

import json
import re
from dataclasses import dataclass


@dataclass
class ParsedLLMOutput:
    answer: str
    citations: list[str]
    parse_ok: bool = True


def parse_and_validate(raw: str, valid_ids: set[str]) -> ParsedLLMOutput:
    """
    Extract JSON from LLM output, validate citation IDs.
    Strips any IDs not in valid_ids.
    Returns ParsedLLMOutput with parse_ok=False if JSON extraction failed.
    """
    data = _extract_json(raw)
    if data is None:
        return ParsedLLMOutput(answer="", citations=[], parse_ok=False)

    answer = str(data.get("answer", "")).strip()
    raw_citations = data.get("citations", [])
    if not isinstance(raw_citations, list):
        raw_citations = []

    clean_citations = [c for c in raw_citations if c in valid_ids]
    return ParsedLLMOutput(answer=answer, citations=clean_citations, parse_ok=True)


def _extract_json(text: str) -> dict | None:
    # Direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Find JSON block inside markdown fences or mixed text
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return None
