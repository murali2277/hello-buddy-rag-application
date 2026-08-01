FROM python:3.11-slim

# Prevent Python from writing pyc files to disk
ENV PYTHONDONTWRITEBYTECODE=1
# Prevent Python from buffering stdout and stderr
ENV PYTHONUNBUFFERED=1
# Set default port
ENV PORT=8000

WORKDIR /app

# Install system utilities if needed for compiling
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies first to cache this layer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of backend application source code
COPY . .

# Expose the API server port
EXPOSE 8000

# Run the server via main.py which starts Uvicorn
CMD ["python", "main.py"]
