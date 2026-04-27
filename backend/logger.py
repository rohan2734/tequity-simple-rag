from __future__ import annotations

import logging
import sys
from typing import Any

from pythonjsonlogger import jsonlogger

_logger = logging.getLogger("docqa")
_handler = logging.StreamHandler(sys.stdout)
_handler.setFormatter(jsonlogger.JsonFormatter("%(asctime)s %(levelname)s %(message)s"))
_logger.addHandler(_handler)
_logger.setLevel(logging.INFO)


def log_query(
    query: str,
    retrieved_ids: list[str],
    reranked_ids: list[str],
    latency_ms: dict[str, float],
    token_usage: dict[str, int],
    error: str | None = None,
    extra: dict[str, Any] | None = None,
) -> None:
    _logger.info(
        "query",
        extra={
            "query": query,
            "retrieved_ids": retrieved_ids,
            "reranked_ids": reranked_ids,
            "latency_ms": latency_ms,
            "token_usage": token_usage,
            "error": error,
            **(extra or {}),
        },
    )


def log_ingest(doc_id: str, chunk_count: int, error: str | None = None) -> None:
    _logger.info(
        "ingest",
        extra={"doc_id": doc_id, "chunk_count": chunk_count, "error": error},
    )
