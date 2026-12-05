# ============================================================
# Stage 1: Build React + Vite frontend
# ============================================================
FROM node:20-alpine AS frontend-builder

WORKDIR /frontend

COPY Querybased-RAG-PDF-main/frontend/package*.json ./
RUN npm ci

COPY Querybased-RAG-PDF-main/frontend/ ./
RUN npm run build

# ============================================================
# Stage 2: FastAPI backend + built frontend runtime
# ============================================================
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    DATA_DIR=/app/data \
    HF_HOME=/app/.cache/huggingface

WORKDIR /app

# Install CPU-only PyTorch first to avoid multi-GB CUDA wheels
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

COPY Querybased-RAG-PDF-main/backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY Querybased-RAG-PDF-main/config.py ./config.py
COPY Querybased-RAG-PDF-main/src ./src
COPY Querybased-RAG-PDF-main/backend ./backend
COPY --from=frontend-builder /frontend/dist ./frontend/dist

RUN mkdir -p /app/data/pdf_files /app/data/vector_store /app/.cache/huggingface

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"8000\")}/health')"

CMD ["sh", "-c", "uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port ${PORT:-8000}"]
