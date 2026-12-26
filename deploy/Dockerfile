FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8000
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt
COPY config config
COPY src src
COPY outputs outputs
COPY app app
USER 10001:10001
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request,os; urllib.request.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/healthz',timeout=3).close()"
CMD ["sh","-c","exec python -m uvicorn app.backend.production:api --host 0.0.0.0 --port \"$PORT\" --no-proxy-headers --no-server-header --limit-concurrency 32 --timeout-keep-alive 5"]
