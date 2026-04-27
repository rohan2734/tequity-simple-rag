from __future__ import annotations

import re
from dataclasses import dataclass, field

import tiktoken

_ENCODER = tiktoken.get_encoding("cl100k_base")

_HEADER_RE = re.compile(
    r"^(#{1,6}\s.+|[A-Z][A-Z\s]{3,}|Chapter\s+\d+|Section\s+[\d.]+)",
    re.MULTILINE,
)


@dataclass
class Chunk:
    chunk_id: str
    text: str
    metadata: dict = field(default_factory=dict)


def chunk_document(
    doc_id: str,
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 75,
) -> list[Chunk]:
    """
    Split text into overlapping token-based chunks.
    Detects section headers and stores them in metadata.
    """
    tokens = _ENCODER.encode(text)
    chunks: list[Chunk] = []
    start = 0
    idx = 0

    while start < len(tokens):
        end = min(start + chunk_size, len(tokens))
        chunk_tokens = tokens[start:end]
        chunk_text = _ENCODER.decode(chunk_tokens)
        header = _detect_header(chunk_text)

        chunks.append(Chunk(
            chunk_id=f"{doc_id}_c{idx}",
            text=chunk_text,
            metadata={
                "doc_id": doc_id,
                "header": header,
                "token_start": start,
                "token_end": end,
            },
        ))

        idx += 1
        if end == len(tokens):
            break
        start = end - chunk_overlap

    return chunks


def _detect_header(text: str) -> str:
    match = _HEADER_RE.search(text)
    return match.group(0).strip() if match else ""
