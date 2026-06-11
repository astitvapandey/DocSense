FROM python:3.11-slim

RUN pip install mlflow==2.13.0 setuptools==69.5.1 --no-cache-dir && \
    apt-get update && apt-get install -y curl && \
    rm -rf /var/lib/apt/lists/*

EXPOSE 5001

CMD ["mlflow", "server", "--host", "0.0.0.0", "--port", "5001"]