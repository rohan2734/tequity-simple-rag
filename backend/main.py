from __future__ import annotations

import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

load_dotenv()

from backend.api.ingest import router as ingest_router
from backend.api.query import router as query_router
from backend.api.config_api import router as config_router
from backend.config import get_config
from backend.retrieval.store import get_store

app = FastAPI(title="DocQA", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ingest_router)
app.include_router(query_router)
app.include_router(config_router)

# Serve frontend
_frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.isdir(_frontend_dir):
    app.mount("/static", StaticFiles(directory=_frontend_dir), name="static")

    from fastapi.responses import FileResponse

    @app.get("/", include_in_schema=False)
    def serve_ui():
        return FileResponse(os.path.join(_frontend_dir, "index.html"))


@app.on_event("startup")
def on_startup():
    cfg = get_config()
    store = get_store()
    store.load(cfg.faiss_index_path, cfg.metadata_path)


@app.get("/health")
def health():
    store = get_store()
    return {"status": "ok", "chunks_stored": 0 if store.is_empty() else "non-zero"}
