FROM python:3.11-slim

WORKDIR /app

# Install dependencies
RUN apt-get update && apt-get install -y curl ca-certificates && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir fastapi==0.115.5 uvicorn[standard]==0.32.0 httpx==0.27.2 aiohttp

COPY app ./app

EXPOSE 11434
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "11434"]
