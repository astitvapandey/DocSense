FROM python:3.11-slim

# install system dependencies needed for PDF processing
RUN apt-get update && apt-get install -y \
    poppler-utils \
    libgl1 \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# install uv
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:$PATH"

WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH"

# copy dependency files first for layer caching
COPY pyproject.toml uv.lock ./

# install dependencies
RUN uv sync --frozen --no-dev

# copy application code
COPY backend/ ./backend/
COPY data/ ./data/

# create directories
RUN mkdir -p chroma_db logs mlruns

# export port
EXPOSE 8000

CMD ["/app/.venv/bin/python", "-m", "backend.main"]