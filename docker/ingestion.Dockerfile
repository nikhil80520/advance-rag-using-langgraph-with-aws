# --- INGESTION MICROSERVICE (BATCH WORKER) ---
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
# Switched libgl1-mesa-glx to libgl1 to fix the "no installation candidate" error
RUN apt-get update && apt-get install -y \
    build-essential \
    libmagic-dev \
    libxcb1 \
    libx11-6 \
    libxrender1 \
    libxext6 \
    libgl1 \
    libgomp1 \
    poppler-utils \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies including Lambda Runtime Client using uv
COPY requirements.txt .
RUN pip install uv && uv pip install --system --no-cache -r requirements.txt awslambdaric

# Copy application code
COPY . .

# Set Environment Variables
ENV PYTHONUNBUFFERED=1

# Start the Lambda handler
ENTRYPOINT [ "python", "-m", "awslambdaric" ]
CMD [ "app.ingestion.lambda_handler.handler" ]
