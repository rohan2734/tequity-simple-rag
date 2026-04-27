from __future__ import annotations

import time

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from backend.config import get_config
from backend.ingestion.embedder import embed_query
from backend.retrieval.store import get_store
from backend.retrieval.semantic import semantic_search
from backend.retrieval.keyword import keyword_search
from backend.retrieval.fusion import reciprocal_rank_fusion
from backend.retrieval.reranker import rerank
from backend.llm.client import call_llm, LLMError
from backend.llm.prompt import build_user_message
from backend.llm.validator import parse_and_validate
from backend.logger import log_query

router = APIRouter(tags=["query"])


class QueryRequest(BaseModel):
    question: str


@router.post("/query")
async def query(request: QueryRequest):
    cfg = get_config()
    store = get_store()
    question = request.question.strip()

    if not question:
        return JSONResponse(status_code=400, content={"error": "question cannot be empty"})

    if store.is_empty():
        return JSONResponse(status_code=400, content={"error": "No documents ingested yet"})

    timings: dict[str, float] = {}
    error_msg: str | None = None
    token_usage = {"input": 0, "output": 0}

    # 1. Embed query
    t0 = time.perf_counter()
    query_vec = embed_query(question, cfg.embedding_provider, cfg.embedding_model)
    timings["embedding_ms"] = round((time.perf_counter() - t0) * 1000, 1)

    # 2. Hybrid retrieval
    t0 = time.perf_counter()
    semantic_results = semantic_search(store, query_vec, cfg.retrieval_top_k)
    keyword_results = keyword_search(store, question, cfg.retrieval_top_k)
    fused = reciprocal_rank_fusion(
        [semantic_results, keyword_results],
        weights=[cfg.semantic_weight, cfg.keyword_weight],
        k_constant=cfg.rrf_k_constant,
    )
    retrieved_ids = [cid for cid, _ in fused]
    timings["retrieval_ms"] = round((time.perf_counter() - t0) * 1000, 1)

    # 3. Rerank
    t0 = time.perf_counter()
    reranked = rerank(
        query=question,
        candidates=fused,
        store_get_chunk=store.get_chunk,
        model_name=cfg.reranker_model,
        top_n=cfg.reranker_top_n,
        enabled=cfg.reranker_enabled,
    )
    reranked_ids = [cid for cid, _ in reranked]
    timings["reranking_ms"] = round((time.perf_counter() - t0) * 1000, 1)

    # 4. Build context for LLM
    chunks_for_llm = []
    for chunk_id, _ in reranked:
        sc = store.get_chunk(chunk_id)
        if sc:
            chunks_for_llm.append({"id": chunk_id, "text": sc.text})

    valid_ids = {c["id"] for c in chunks_for_llm}
    user_message = build_user_message(question, chunks_for_llm, cfg.llm_user_prompt_template)

    # 5. LLM call with retry
    t0 = time.perf_counter()
    answer = ""
    citations: list[str] = []
    attempts = cfg.llm_retries + 1

    for attempt in range(attempts):
        try:
            llm_resp = await call_llm(
                system_prompt=cfg.llm_system_prompt,
                user_message=user_message,
                provider=cfg.llm_provider,
                model=cfg.llm_model,
                max_tokens=cfg.llm_max_tokens,
                timeout_sec=cfg.llm_timeout_sec,
            )
            token_usage = {
                "input": llm_resp.input_tokens,
                "output": llm_resp.output_tokens,
            }
            parsed = parse_and_validate(llm_resp.content, valid_ids)
            if parsed.parse_ok:
                answer = parsed.answer
                citations = parsed.citations
                error_msg = None
                break
            # JSON parse failed — retry
            error_msg = "LLM response parse failure"
        except LLMError as exc:
            error_msg = str(exc)
            if not exc.retryable:
                break

    timings["llm_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    timings["total_ms"] = sum(timings.values())

    log_query(
        query=question,
        retrieved_ids=retrieved_ids,
        reranked_ids=reranked_ids,
        latency_ms=timings,
        token_usage=token_usage,
        error=error_msg,
    )

    if error_msg and not answer:
        return JSONResponse(
            status_code=503,
            content={
                "error": error_msg,
                "retryable": True,
                "latency_ms": timings,
            },
        )

    return {
        "answer": answer,
        "citations": citations,
        "latency_ms": timings,
        "token_usage": token_usage,
    }
