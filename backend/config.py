from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class AppConfig(BaseModel):
    # --- Embedding ---
    embedding_provider: Literal["openai", "local"] = "openai"
    embedding_model: str = "text-embedding-3-small"
    embedding_batch_size: int = Field(64, ge=1, le=512)

    # --- Chunking ---
    chunk_size: int = Field(500, ge=50, le=4000, description="Tokens per chunk")
    chunk_overlap: int = Field(75, ge=0, le=500, description="Overlap tokens between chunks")

    # --- Retrieval ---
    retrieval_top_k: int = Field(20, ge=1, le=100, description="Candidates from FAISS + BM25")
    semantic_weight: float = Field(0.6, ge=0.0, le=1.0)
    keyword_weight: float = Field(0.4, ge=0.0, le=1.0)
    rrf_k_constant: int = Field(60, ge=1, le=200)

    # --- Reranker ---
    reranker_enabled: bool = True
    reranker_model: str = "BAAI/bge-reranker-base"
    reranker_top_n: int = Field(5, ge=1, le=20)

    # --- LLM ---
    llm_provider: Literal["anthropic", "openai"] = "anthropic"
    llm_model: str = "claude-haiku-4-5-20251001"
    llm_max_tokens: int = Field(1024, ge=64, le=8192)
    llm_timeout_sec: float = Field(2.5, ge=0.5, le=30.0)
    llm_retries: int = Field(1, ge=0, le=3)

    # --- Prompts ---
    llm_system_prompt: str = (
        "You are a precise document QA assistant. "
        "Answer ONLY using the provided chunks. "
        "Always respond with valid JSON: "
        '{"answer": "<your answer>", "citations": ["<chunk_id>", ...]}'
    )
    llm_user_prompt_template: str = (
        "Question: {{ question }}\n\n"
        "Chunks:\n{{ chunks_json }}\n\n"
        "Respond ONLY with JSON: "
        '{"answer": "...", "citations": ["chunk_id", ...]}'
    )

    # --- Storage ---
    faiss_index_path: str = "./data/index.faiss"
    metadata_path: str = "./data/metadata.json"


# Single mutable global instance — all modules import this
_config = AppConfig()


def get_config() -> AppConfig:
    return _config


def update_config(partial: dict) -> AppConfig:
    global _config
    updated = _config.model_copy(update=partial)
    AppConfig.model_validate(updated.model_dump())  # validate before committing
    _config = updated
    return _config
