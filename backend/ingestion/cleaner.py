from __future__ import annotations

import re
from collections import Counter


def clean_text(text: str) -> str:
    text = _remove_repeated_lines(text)
    text = _join_broken_lines(text)
    text = _normalize_whitespace(text)
    return text.strip()


def _remove_repeated_lines(text: str, threshold: int = 3) -> str:
    """Remove lines that appear identically many times (headers/footers)."""
    lines = text.splitlines()
    counts = Counter(line.strip() for line in lines if line.strip())
    return "\n".join(
        line for line in lines
        if counts.get(line.strip(), 0) < threshold
    )


def _join_broken_lines(text: str) -> str:
    """Join lines that end mid-sentence (no punctuation at end)."""
    sentence_end = re.compile(r"[.!?:;]$")
    result: list[str] = []
    buffer = ""
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            if buffer:
                result.append(buffer)
                buffer = ""
            result.append("")
            continue
        if buffer and not sentence_end.search(buffer):
            buffer = buffer + " " + stripped
        else:
            if buffer:
                result.append(buffer)
            buffer = stripped
    if buffer:
        result.append(buffer)
    return "\n".join(result)


def _normalize_whitespace(text: str) -> str:
    text = re.sub(r"\x00", "", text)             # null bytes
    text = re.sub(r" {2,}", " ", text)           # multiple spaces
    text = re.sub(r"\n{3,}", "\n\n", text)       # excessive blank lines
    return text
