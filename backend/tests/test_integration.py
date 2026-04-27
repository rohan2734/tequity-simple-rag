"""
End-to-end integration test.
- Mocks the LLM call so no API key is needed.
- Mocks embeddings with random vectors (deterministic via seed).
- Runs real chunking, real FAISS, real BM25, real RRF.
"""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

import numpy as np
import pytest
from httpx import AsyncClient, ASGITransport

from backend.retrieval.store import _store


# ── helpers ────────────────────────────────────────────────────────────────

DOC_1 = {
    "id": "doc1",
    "content": (
        "The transformer architecture was introduced in 2017 by Vaswani et al. "
        "It uses self-attention mechanisms to process sequences in parallel. "
        "This made training much faster than recurrent networks."
    ),
}
DOC_2 = {
    "id": "doc2",
    "content": (
        "BERT is a pre-trained language model based on transformers. "
        "It was introduced by Google in 2018 and achieved state-of-the-art "
        "results on many NLP benchmarks."
    ),
}

MOCK_ANSWER = "The transformer architecture uses self-attention mechanisms."
MOCK_CITATION = "doc1_c0"


def _fake_embed(texts, model, batch_size):
    rng = np.random.default_rng(42)
    vectors = rng.random((len(texts), 128)).astype(np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / norms


def _make_llm_response(chunk_ids: list[str]):
    from backend.llm.client import LLMResponse
    payload = json.dumps({"answer": MOCK_ANSWER, "citations": chunk_ids[:1]})
    return LLMResponse(content=payload, input_tokens=100, output_tokens=50)


# ── fixture ────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def reset_store():
    """Reset the global store between tests."""
    from backend.retrieval import store as store_mod
    store_mod._store.__init__()
    yield
    store_mod._store.__init__()


@pytest.fixture()
def app():
    from backend.main import app as fastapi_app
    return fastapi_app


# ── tests ──────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_ingest_and_query_end_to_end(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:

        # Patch embedding to avoid real API call
        with patch("backend.ingestion.embedder._embed_openai", side_effect=_fake_embed), \
             patch("backend.retrieval.reranker._load_cross_encoder", return_value=None):

            # --- Ingest ---
            resp = await client.post(
                "/ingest",
                json={"documents": [DOC_1, DOC_2]},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["status"] == "processing"
            assert body["doc_count"] == 2

            # Background task runs synchronously in test context
            # Force it by calling the private function directly
            from backend.api.ingest import _run_ingest
            from backend.api.ingest import DocumentInput
            docs = [DocumentInput(**DOC_1), DocumentInput(**DOC_2)]
            _run_ingest(docs)

        # --- Query (mock LLM, mock query embedding) ---
        store = _store
        # Get a real chunk_id from the store
        corpus_texts, corpus_ids = store.get_corpus()
        assert corpus_ids, "Store should have chunks after ingest"
        first_chunk_id = corpus_ids[0]

        mock_llm_resp = _make_llm_response([first_chunk_id])

        with patch("backend.ingestion.embedder._embed_openai", side_effect=_fake_embed), \
             patch("backend.llm.client._call_anthropic", new_callable=AsyncMock, return_value=mock_llm_resp), \
             patch("backend.retrieval.reranker._load_cross_encoder", return_value=None):

            resp = await client.post("/query", json={"question": "What is a transformer?"})
            assert resp.status_code == 200
            body = resp.json()

            # Answer is present
            assert body["answer"] == MOCK_ANSWER

            # Citations are valid chunk IDs
            assert isinstance(body["citations"], list)
            for cid in body["citations"]:
                assert cid in corpus_ids, f"Citation {cid!r} not in stored chunks"

            # Latency breakdown present
            assert "latency_ms" in body
            assert "total_ms" in body["latency_ms"]

            # Token usage present
            assert "token_usage" in body
            assert body["token_usage"]["input"] > 0


@pytest.mark.asyncio
async def test_query_empty_store_returns_400(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/query", json={"question": "anything"})
        assert resp.status_code == 400
        assert "No documents ingested" in resp.json()["error"]


@pytest.mark.asyncio
async def test_llm_timeout_returns_503(app):
    from backend.api.ingest import _run_ingest, DocumentInput

    docs = [DocumentInput(**DOC_1)]
    with patch("backend.ingestion.embedder._embed_openai", side_effect=_fake_embed):
        _run_ingest(docs)

    import asyncio

    async def _timeout(*args, **kwargs):
        raise asyncio.TimeoutError()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        with patch("backend.ingestion.embedder._embed_openai", side_effect=_fake_embed), \
             patch("backend.llm.client._call_anthropic", new_callable=AsyncMock, side_effect=_timeout), \
             patch("backend.retrieval.reranker._load_cross_encoder", return_value=None):

            resp = await client.post("/query", json={"question": "transformers?"})
            assert resp.status_code == 503
            body = resp.json()
            assert "error" in body
            assert body["retryable"] is True


@pytest.mark.asyncio
async def test_config_get_and_put(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # GET default config
        resp = await client.get("/config")
        assert resp.status_code == 200
        cfg = resp.json()
        assert cfg["chunk_size"] == 500

        # PUT update chunk_size
        resp = await client.put("/config", json={"chunk_size": 300})
        assert resp.status_code == 200
        assert resp.json()["chunk_size"] == 300

        # Verify GET reflects update
        resp = await client.get("/config")
        assert resp.json()["chunk_size"] == 300
