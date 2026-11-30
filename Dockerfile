# Optional, for a fully reproducible environment (not required).  docker build -t lakewatch .
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless procps && rm -rf /var/lib/apt/lists/*
ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
WORKDIR /app
COPY pyproject.toml requirements.txt README.md ./
COPY src ./src
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir -e .
COPY config ./config
COPY docs ./docs
EXPOSE 8000
CMD ["python", "-m", "lakewatch", "serve", "--host", "0.0.0.0"]
