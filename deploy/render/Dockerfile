# LakeWatch API for Render. Build context is the repository root:
#   docker build -f deploy/render/Dockerfile -t lakewatch-api .
# Serves the data products already committed to the repository.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LAKEWATCH_ROOT=/app

WORKDIR /app

COPY deploy/render/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY deploy/render/main.py ./
COPY src/lakewatch/__init__.py ./lakewatch/
COPY src/lakewatch/api ./lakewatch/api
COPY data/processed ./data/processed
COPY deploy/render/layers ./data/interim/layers
COPY outputs/figures ./outputs/figures

EXPOSE 8000
CMD ["python", "main.py"]
