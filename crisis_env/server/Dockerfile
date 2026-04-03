# Production-ready Dockerfile for Crisis Intelligence Environment
# Minimal, stable, HF Spaces compatible

FROM python:3.11-slim

WORKDIR /app

# Ensure Python can find modules in /app
ENV PYTHONPATH=/app:$PYTHONPATH

# Install system dependencies (minimal)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY . /app/

# Install Python dependencies
RUN pip install --no-cache-dir -r /app/server/requirements.txt

# Expose HF Spaces default port
EXPOSE 7860

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:7860/health || exit 1

# Start FastAPI server on 0.0.0.0:7860 (HF Spaces requirement)
# Build context expected from crisis_env/ directory
# Module path: server.app (since server/ is at /app/server/ after COPY)
CMD ["uvicorn", "server.app:app", "--host", "0.0.0.0", "--port", "7860"]
