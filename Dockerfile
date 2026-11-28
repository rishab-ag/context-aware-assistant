FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt requirements-docker.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-docker.txt \
    && python -c "import sqlite3; c = sqlite3.connect(':memory:'); c.execute('CREATE VIRTUAL TABLE fts_check USING fts5(content)')" \
    && groupadd --gid 10001 pilot \
    && useradd --uid 10001 --gid pilot --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin pilot \
    && mkdir -p /data \
    && chown 10001:10001 /data

COPY . /app
USER 10001:10001
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider"]
