FROM python:3.12-slim

WORKDIR /app

# Air-gapped CPU processing stack: OpenJDK 17 (MPXJ), Node.js 20 (ECharts SSR + Sharp), local fonts
RUN apt-get update && apt-get install -y --no-install-recommends \
    openjdk-17-jre-headless \
    curl \
    gnupg \
    libpq5 \
    libgomp1 \
    libglib2.0-0 \
    libgl1 \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

COPY backend/pyproject.toml /app/backend/pyproject.toml
RUN pip install --no-cache-dir -e /app/backend \
    celery>=5.4.0 \
    JPype1>=1.5.0 \
    PyMuPDF>=1.24.0 \
    onnxruntime>=1.19.0 \
    rapidocr-onnxruntime>=1.3.0 \
    tokenizers>=0.20.0 \
    numpy>=1.26.0 \
    pillow>=10.4.0

COPY workers /app/workers
COPY backend /app/backend
COPY flux_core /app/flux_core
COPY portal/public/fonts /usr/share/fonts/truetype/vazirmatn

# Install Node.js chart renderer dependencies offline-ready inside image
WORKDIR /app/workers/chart_renderer
RUN if [ -f package.json ]; then npm install --omit=dev; fi

WORKDIR /app
ENV PYTHONPATH=/app:/app/backend
ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
ENV EMBEDDING_ONNX_MODEL_PATH=/opt/models/onnx-multilingual-e5-int8
ENV PADDLEOCR_ONNX_DIR=/opt/models/paddleocr-onnx
ENV TIKTOKEN_CACHE_DIR=/app/flux_core/tokenizer_cache

CMD ["celery", "-A", "workers.celery_app", "worker", "--loglevel=info"]
