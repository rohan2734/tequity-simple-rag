from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel

from backend.config import get_config
from backend.ingestion.cleaner import clean_text
from backend.ingestion.chunker import chunk_document
from backend.ingestion.embedder import embed_chunks
from backend.retrieval.store import get_store

router = APIRouter(tags=["ingest"])


class DocumentInput(BaseModel):
    id: str
    content: str


class IngestRequest(BaseModel):
    documents: list[DocumentInput]


@router.post("/ingest")
def ingest(request: IngestRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(_run_ingest, request.documents)
    return {"status": "processing", "doc_count": len(request.documents)}


def _run_ingest(documents: list[DocumentInput]) -> None:
    cfg = get_config()
    store = get_store()
    all_chunks = []

    for doc in documents:
        text = clean_text(doc.content)
        chunks = chunk_document(
            doc_id=doc.id,
            text=text,
            chunk_size=cfg.chunk_size,
            chunk_overlap=cfg.chunk_overlap,
        )
        all_chunks.extend(chunks)

    if not all_chunks:
        return

    vectors = embed_chunks(
        all_chunks,
        provider=cfg.embedding_provider,
        model=cfg.embedding_model,
        batch_size=cfg.embedding_batch_size,
    )
    store.add(all_chunks, vectors)
    store.save(cfg.faiss_index_path, cfg.metadata_path)
