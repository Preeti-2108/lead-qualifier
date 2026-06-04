FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for layer caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p logs output_examples/emails input_examples

# Expose port
EXPOSE 8000

# Environment variables (overridden at runtime via --env-file or -e flags)
ENV OPENAI_BASE_URL=https://compass.core42.ai/v1
ENV DEFAULT_MODEL=gpt-4.1
ENV REASONING_MODEL=gpt-5.1
ENV EMBEDDING_MODEL=text-embedding-3-large

# Run the API server
CMD ["python", "run.py", "serve"]
