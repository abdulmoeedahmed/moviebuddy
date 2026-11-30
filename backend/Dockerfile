# MovieBuddy API container (FastAPI). Used by docker-compose.yml, where it runs
# on private networks only: the website container talks to it, it talks to the
# database container, and nothing outside can reach it directly.
#
#   docker compose up --build          (from the repository root)

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    ENVIRONMENT=production

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app

# Run as an unprivileged user that owns nothing it could change
RUN useradd --no-create-home --shell /usr/sbin/nologin moviebuddy
USER moviebuddy

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=5 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"

# Behind the website container's nginx: trust its forwarded client address
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips=*"]
