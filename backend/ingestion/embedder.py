from __future__ import annotations

import os
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from backend.ingestion.chunker import Chunk


def embed_chunks(chunks: list["Chunk"], provider: str, model: str, batch_size: int) -> np.ndarray:
    """Return (n, dim) float32 array, L2-normalized (cosine-ready)."""
    texts = [c.text for c in chunks]
    if provider == "openai":
        vectors = _embed_openai(texts, model, batch_size)
    elif provider == "local":
        vectors = _embed_local(texts, model, batch_size)
    else:
        raise ValueError(f"Unknown embedding provider: {provider}")
    return _normalize(vectors)


def embed_query(text: str, provider: str, model: str) -> np.ndarray:
    """Return (1, dim) float32 array, L2-normalized."""
    return embed_chunks(
        [type("_Q", (), {"text": text})()],  # duck-type Chunk
        provider, model, batch_size=1,
    )


def _embed_openai(texts: list[str], model: str, batch_size: int) -> np.ndarray:
    from openai import OpenAI
    client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
    all_vectors: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i: i + batch_size]
        response = client.embeddings.create(input=batch, model=model)
        all_vectors.extend([item.embedding for item in response.data])
    return np.array(all_vectors, dtype=np.float32)


def _embed_local(texts: list[str], model: str, batch_size: int) -> np.ndarray:
    from sentence_transformers import SentenceTransformer
    st = SentenceTransformer(model)
    vectors = st.encode(texts, batch_size=batch_size, show_progress_bar=False, normalize_embeddings=False)
    return np.array(vectors, dtype=np.float32)


def _normalize(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return vectors / norms
