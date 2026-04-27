from __future__ import annotations

import json
import os
import threading
from dataclasses import asdict, dataclass, field
from typing import Optional

import faiss
import numpy as np

from backend.ingestion.chunker import Chunk


@dataclass
class StoredChunk:
    chunk_id: str
    text: str
    doc_id: str
    header: str = ""
    token_start: int = 0
    token_end: int = 0


class VectorStore:
    """
    Thread-safe in-process store:
      - FAISS IndexFlatIP for semantic search (inner product on normalized vecs = cosine)
      - dict for metadata keyed by FAISS row index
      - list of texts for BM25 corpus
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._index: Optional[faiss.IndexFlatIP] = None
        self._meta: dict[int, StoredChunk] = {}          # row_idx -> chunk
        self._id_to_row: dict[str, int] = {}             # chunk_id -> row_idx
        self._corpus: list[str] = []                     # ordered texts for BM25
        self._corpus_ids: list[str] = []                 # parallel chunk_id list

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    def add(self, chunks: list[Chunk], vectors: np.ndarray) -> None:
        assert len(chunks) == vectors.shape[0]
        with self._lock:
            if self._index is None:
                dim = vectors.shape[1]
                self._index = faiss.IndexFlatIP(dim)

            base_row = self._index.ntotal
            self._index.add(vectors)

            for i, chunk in enumerate(chunks):
                row = base_row + i
                sc = StoredChunk(
                    chunk_id=chunk.chunk_id,
                    text=chunk.text,
                    doc_id=chunk.metadata.get("doc_id", ""),
                    header=chunk.metadata.get("header", ""),
                    token_start=chunk.metadata.get("token_start", 0),
                    token_end=chunk.metadata.get("token_end", 0),
                )
                self._meta[row] = sc
                self._id_to_row[chunk.chunk_id] = row
                self._corpus.append(chunk.text)
                self._corpus_ids.append(chunk.chunk_id)

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def search(self, query_vec: np.ndarray, k: int) -> list[tuple[str, float]]:
        """Return [(chunk_id, score)] sorted descending."""
        with self._lock:
            if self._index is None or self._index.ntotal == 0:
                return []
            k = min(k, self._index.ntotal)
            scores, indices = self._index.search(query_vec, k)
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1:
                    continue
                chunk = self._meta.get(idx)
                if chunk:
                    results.append((chunk.chunk_id, float(score)))
            return results

    def get_chunk(self, chunk_id: str) -> Optional[StoredChunk]:
        row = self._id_to_row.get(chunk_id)
        if row is None:
            return None
        return self._meta.get(row)

    def get_corpus(self) -> tuple[list[str], list[str]]:
        """Return (texts, chunk_ids) for BM25 indexing."""
        with self._lock:
            return list(self._corpus), list(self._corpus_ids)

    def is_empty(self) -> bool:
        with self._lock:
            return self._index is None or self._index.ntotal == 0

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def save(self, index_path: str, meta_path: str) -> None:
        with self._lock:
            if self._index is None:
                return
            os.makedirs(os.path.dirname(index_path), exist_ok=True)
            faiss.write_index(self._index, index_path)
            serializable = {
                str(k): asdict(v) for k, v in self._meta.items()
            }
            with open(meta_path, "w") as f:
                json.dump({
                    "meta": serializable,
                    "id_to_row": self._id_to_row,
                    "corpus_ids": self._corpus_ids,
                    "corpus": self._corpus,
                }, f)

    def load(self, index_path: str, meta_path: str) -> None:
        if not os.path.exists(index_path) or not os.path.exists(meta_path):
            return
        with self._lock:
            self._index = faiss.read_index(index_path)
            with open(meta_path) as f:
                data = json.load(f)
            self._meta = {int(k): StoredChunk(**v) for k, v in data["meta"].items()}
            self._id_to_row = {k: int(v) for k, v in data["id_to_row"].items()}
            self._corpus_ids = data["corpus_ids"]
            self._corpus = data["corpus"]


# Global singleton
_store = VectorStore()


def get_store() -> VectorStore:
    return _store
