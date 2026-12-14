FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY backend/pyproject.toml /app/backend/pyproject.toml
RUN pip install --no-cache-dir -e /app/backend

COPY backend /app/backend
COPY flux_core /app/flux_core
COPY db /app/db
COPY workers ./workers

ENV PYTHONPATH=/app:/app/backend
ENV TIKTOKEN_CACHE_DIR=/app/flux_core/tokenizer_cache

EXPOSE 8000
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
