# ── Stage 1: dependency installer ─────────────────────────────────────────
# Code is NOT copied here — it lives on a volume mount at /app.
# Rebuild this image only when requirements.txt changes.

FROM python:3.11-slim

# System libraries required by the Python packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    # PyMuPDF (PDF rendering)
    libglib2.0-0 \
    libgl1 \
    # FAISS (OpenMP threading)
    libgomp1 \
    # pytesseract OCR fallback
    tesseract-ocr \
    # sentence-transformers / torch
    libstdc++6 \
    # build tools needed by some wheels
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy only the dependency manifest so layer is cached independently of code
COPY requirements.txt /tmp/requirements.txt

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /tmp/requirements.txt

# Data directory for FAISS index persistence (also volume-mounted in compose)
RUN mkdir -p /app/data

EXPOSE 8000

# Code is mounted at /app at runtime — launch directly
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
