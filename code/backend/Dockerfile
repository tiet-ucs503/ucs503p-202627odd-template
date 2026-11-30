FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBUG=false \
    UPLOAD_DIR=/app/uploads

# requirements.txt is exported from uv.lock; runtime and local dependencies match.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY alembic ./alembic
COPY scripts ./scripts
COPY alembic.ini pyproject.toml uv.lock ./
COPY API_DOCUMENTATION.md openapi.json README.md DEPLOYMENT.md ./
RUN useradd --create-home --uid 10001 app \
    && mkdir -p /app/uploads/images \
    && chown -R app:app /app
USER app
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
