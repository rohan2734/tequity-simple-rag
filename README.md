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

## Quick start with sample data

The repo ships with `sample_documents.md` — a set of 10 company policy documents ready to ingest.

### Ingest via the UI

1. Open [http://localhost:8000](http://localhost:8000)
2. In the **Batch Ingest (JSON)** panel, paste the JSON array below and click **Ingest Batch**:


```json
[
  {"id":"doc1","content":"# Leave Policy\n\nEmployees are entitled to 20 days of paid leave annually. Sick leave is capped at 10 days. Leave requests must be approved by managers."},
  {"id":"doc2","content":"# Remote Work Policy\n\nEmployees may work remotely up to 3 days per week. Full remote work is only allowed for senior staff with approval."},
  {"id":"doc3","content":"# Travel Reimbursement Policy\n\nEmployees will be reimbursed for travel expenses including flights, hotels, and meals. Receipts must be submitted within 30 days."},
  {"id":"doc4","content":"# IT Security Policy\n\nAll employees must use two-factor authentication. Passwords must be rotated every 90 days. Sharing credentials is strictly prohibited."},
  {"id":"doc5","content":"# Expense Policy\n\nEmployees can claim office-related expenses up to $1000 per year. All claims must be approved by finance."},
  {"id":"doc6","content":"# Promotion Policy\n\nEmployees are eligible for promotion after 2 years of service. Performance reviews are conducted annually."},
  {"id":"doc7","content":"# Termination Policy\n\nEmployees may be terminated for misconduct or poor performance. A notice period of 30 days is required."},
  {"id":"doc8","content":"# Training Policy\n\nEmployees are encouraged to attend training programs. The company covers up to $2000 annually for training costs."},
  {"id":"doc9","content":"# Work Hours Policy\n\nStandard work hours are 9 AM to 6 PM. Overtime must be approved by managers."},
  {"id":"doc10","content":"# Data Privacy Policy\n\nEmployee data must be handled securely. Access is restricted to authorized personnel only."}
]
```

After clicking **Ingest Batch** all 10 documents appear in the **Ingested Documents** list. The LLM section shows the model dropdown populated for the selected provider:

![Ingested documents and LLM model dropdown](image-1.png)

### Ingest via curl

```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d @sample_documents.md
```

> `sample_documents.md` is valid JSON — curl sends it directly as the request body.

### Sample queries

Once ingested, use the **Query** panel (or `POST /query`) to test with these questions:

**Simple factual**
- What is the annual leave entitlement?
- How many remote work days are allowed per week?
- What is the notice period for termination?

**Cross-document reasoning**
- Compare leave policy and remote work policy
- What benefits are provided for both travel and training?
- What approvals are required across expense and travel policies?

**Keyword-heavy (exercises BM25)**
- What is the reimbursement deadline?
- What is the password rotation policy?
- What is the expense limit per year?

**Missing context (should fail gracefully)**
- Why was the leave policy set to 20 days?
- Who decided the promotion criteria?
- What is the future plan for remote work?

> Expected: the system replies with "insufficient information" for these — it will not hallucinate.

Example response for a simple factual query — the answer cites the exact chunk ID it sourced from, with a full latency and token breakdown:

![Query result with citation and latency](image.png)

**Multi-hop reasoning**
- What policies require manager approval?
- Which policies involve financial limits?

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
| **LLM** | Provider (`anthropic` / `openai`) — switching the provider updates the model dropdown automatically |
| **Prompts** | System prompt and user prompt template (Jinja2) |

**Available LLM models by provider**

| Provider | Models |
|---|---|
| **Anthropic** | Claude Haiku 4.5 · Claude Sonnet 4.6 · Claude Opus 4.7 |
| **OpenAI** | GPT-4o mini · GPT-4o · GPT-4 Turbo · GPT-3.5 Turbo |

### Recommended config for OpenAI-only setup

| Field | Value |
|---|---|
| Embedding provider | `openai` |
| Embedding model | `text-embedding-3-small` |
| LLM provider | `openai` |
| LLM model | `GPT-4o mini` (selected from dropdown) |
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

