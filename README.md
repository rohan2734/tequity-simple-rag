# DocQA

A production-ready document QA service combining hybrid retrieval (FAISS + BM25), reciprocal rank fusion, optional BGE reranking, and structured LLM responses with guaranteed citations.

## Architecture

```
Query
  │
  ├─ embed query (OpenAI / local)
  ├─ FAISS semantic search  ──┐
  ├─ BM25 keyword search    ──┴─ RRF fusion ── BGE reranker ── LLM ── validate ── response
  │
Ingest
  │
  └─ clean ── chunk (token-sliding-window) ── embed ── FAISS store ── persist to disk
```

Frontend (plain HTML/JS) is served by FastAPI at `/`. All pipeline parameters are configurable live from the UI without restarting the server.

---

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (includes Docker Compose)
- An **OpenAI API key** (or Anthropic key if using Claude models)

No Python, Node, or any other runtime needs to be installed locally — everything runs inside Docker.

---

## Setup

### 1. Clone / download the project

```bash
git clone <repo-url>
cd tequity
```

### 2. Create your `.env` file

```bash
cp .env.example .env
```

Open `.env` and add your key(s):

```env
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=        # leave blank if you only have OpenAI
```

### 3. Build and start

```bash
docker compose up --build
```

The first build downloads and installs all Python dependencies inside the image (~3–5 minutes depending on your connection). Subsequent starts are instant because the image is cached.

The server is ready when you see:

```
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 4. Open the UI

Navigate to [http://localhost:8000](http://localhost:8000)

---

## Using the UI

### Config sidebar (left panel)

Every pipeline parameter is editable here. Click **Save Config** to apply changes — no restart needed.

| Section | Key settings |
|---|---|
| **Embedding** | Provider (`openai` / `local`), model name, batch size |
| **Chunking** | Token chunk size, overlap |
| **Retrieval** | Top-k candidates, semantic vs keyword weight, RRF k |
| **Reranker** | Enable/disable, model, top-n output |
| **LLM** | Provider (`anthropic` / `openai`), model, max tokens, timeout, retries |
| **Prompts** | System prompt and user prompt template (Jinja2) |

### Recommended config for OpenAI-only setup

| Field | Value |
|---|---|
| Embedding provider | `openai` |
| Embedding model | `text-embedding-3-small` |
| LLM provider | `openai` |
| LLM model | `gpt-4o-mini` |
| Reranker | **disabled** |

### Ingesting documents

1. Go to **Ingest Document** panel
2. Enter a document ID (e.g. `doc1`) and paste the text content
3. Click **Ingest Document** — processing runs in the background

For multiple documents at once, use **Batch Ingest** with a JSON array:

```json
[
  {"id": "doc1", "content": "..."},
  {"id": "doc2", "content": "..."}
]
```

### Querying

Type your question in the **Query** panel and press **Ask** (or hit Enter).

The response shows:
- The answer
- Citation chips (chunk IDs that support the answer) — click any chip to see its ID
- Latency breakdown (embedding / retrieval / reranking / LLM)
- Token usage

---

## API Reference

### `POST /ingest`

```json
{
  "documents": [
    {"id": "doc1", "content": "..."}
  ]
}
```

Response:
```json
{"status": "processing", "doc_count": 1}
```

### `POST /query`

```json
{"question": "What is X?"}
```

Response:
```json
{
  "answer": "X is ...",
  "citations": ["doc1_c2", "doc1_c5"],
  "latency_ms": {
    "embedding_ms": 95.0,
    "retrieval_ms": 8.2,
    "reranking_ms": 0.0,
    "llm_ms": 740.5,
    "total_ms": 843.7
  },
  "token_usage": {"input": 420, "output": 112}
}
```

### `GET /config`

Returns the current configuration as JSON.

### `PUT /config`

Accepts a partial or full config object. Changes apply immediately.

```bash
curl -X PUT http://localhost:8000/config \
  -H "Content-Type: application/json" \
  -d '{"llm_provider": "openai", "llm_model": "gpt-4o-mini", "reranker_enabled": false}'
```

### `GET /health`

```json
{"status": "ok", "chunks_stored": "non-zero"}
```

---

## Running tests

Tests run inside the container so they use the exact same environment:

```bash
docker compose exec docqa pytest
```

Or start a one-off container without affecting the running server:

```bash
docker compose run --rm docqa pytest
```

The integration test suite:
- Mocks the LLM (no API key needed)
- Mocks embeddings (deterministic random vectors)
- Runs real FAISS, BM25, RRF, chunking
- Covers: end-to-end query, empty store 400, LLM timeout 503, config GET/PUT

---

## Development workflow

Your local code is **volume-mounted** into the container at `/app`. Uvicorn runs with `--reload`, so:

- Edit any `.py` file locally → server reloads automatically (no rebuild needed)
- Edit `frontend/` files → refresh the browser
- Change `requirements.txt` → rebuild the image: `docker compose up --build`

---

## Data persistence

FAISS index and metadata are stored in a Docker **named volume** (`docqa_data`), separate from the code mount. This means:

- Ingested documents survive container restarts and `docker compose down`
- Only `docker compose down -v` removes the stored data

---

## Stopping

```bash
docker compose down          # stop containers, keep data volume
docker compose down -v       # stop containers AND delete stored data
```

---

## Troubleshooting

**Port 8000 already in use**
```bash
# Change the host port in docker-compose.yml
ports:
  - "8080:8000"   # access at localhost:8080
```

**`OPENAI_API_KEY` not found error**
Make sure `.env` exists and contains your key. It must be in the project root (same folder as `docker-compose.yml`).

**Reranker hangs on first query**
The BGE model downloads ~1 GB on first use. Either wait, or disable the reranker in the UI config panel.

**`No documents ingested yet` on query**
Ingestion is async — wait a moment after clicking Ingest before querying, especially for large documents.

