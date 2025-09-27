FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/
COPY scripts/ ./scripts/
COPY data/ ./data/
COPY .env.example .env

# Create necessary directories
RUN mkdir -p data/vectordb

# Setup RAG after copying data
RUN python scripts/setup_rag.py

# Expose port
EXPOSE 8000

# Run application
CMD ["python", "-m", "src.main"]