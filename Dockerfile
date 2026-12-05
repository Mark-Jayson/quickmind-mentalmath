# ── Stage 1: build the Vue frontend ─────────────────────────────
FROM node:22-alpine AS frontend
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY index.html vite.config.js Favicon.png ./
COPY src ./src
RUN npm run build


# ── Stage 2: Python API that also serves the built frontend ─────
FROM python:3.12-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY api ./api
COPY sql ./sql
COPY --from=frontend /app/dist ./dist

RUN useradd --create-home --uid 10001 appuser
USER appuser

# Railway provides $PORT at runtime.
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn api.index:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
