#!/bin/bash
# Railway startup script — ingest RAG docs then start server
echo "Ingesting RAG knowledge base..."
python -m app.rag.ingest || echo "RAG ingest skipped"
echo "Starting NutriMind AI backend..."
exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
