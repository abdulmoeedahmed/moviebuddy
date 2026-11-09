# MovieBuddy production image: one container serves the website and the API.
#
#   Stage 1 builds the React site (frontend/dist).
#   Stage 2 runs FastAPI, which serves /api/... and the built site for every other path.
#
# Render builds this automatically from the repository (see render.yaml).
# Local test:  docker build -t moviebuddy .  &&  docker run -p 8000:8000 --env-file backend/.env moviebuddy

# ---- Stage 1: build the website ------------------------------------------------
FROM node:20-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---- Stage 2: API + built website -------------------------------------------------
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    FRONTEND_DIST=/app/static \
    ENVIRONMENT=production

WORKDIR /app
COPY backend/requirements.txt .
RUN pip install -r requirements.txt

COPY backend/app ./app
COPY --from=web /web/dist ./static

# Run as an unprivileged user
RUN useradd --create-home moviebuddy
USER moviebuddy

EXPOSE 8000
# Render sets $PORT; --proxy-headers so client IPs/HTTPS are seen correctly behind its proxy
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
