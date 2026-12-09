FROM python:3.11-slim

# Install system dependencies needed for building Python packages
RUN apt-get update && apt-get install -y \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
EXPOSE 8000
# Run the bot and API
CMD ["python", "start.py"]
