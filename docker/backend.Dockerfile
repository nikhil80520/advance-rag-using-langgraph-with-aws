# --- BACKEND MICROSERVICE (API + AGENT) ---
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies (needed for some PDF parsing libraries)
RUN apt-get update && apt-get install -y \
    build-essential \
    libmagic-dev \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies using uv for blazing fast installs
COPY requirements.txt .
RUN pip install uv && uv pip install --system --no-cache -r requirements.txt

# Copy application code
COPY . .

# Set Environment Variables
ENV PYTHONUNBUFFERED=1
ENV PORT=8080

# Cloud Run uses the PORT env var
EXPOSE 8080

# Start the FastAPI application
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
