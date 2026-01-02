FROM python:3.11-slim
WORKDIR /app

# System Dependencies for psycopg2 and cffi
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    git \
    && rm -rf /var/lib/apt/lists/*

# Python Dependency Installation
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code ONLY after installing dependencies
COPY pyproject.toml .
COPY src src

# Install the project itself in editable mode
RUN pip install --no-cache-dir -e .

# Default command (will be overridden by docker-compose for dev)
CMD ["python", "main.py"]
