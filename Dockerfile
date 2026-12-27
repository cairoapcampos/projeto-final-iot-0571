FROM python:3.11-slim

LABEL org.opencontainers.image.source="https://github.com/cairoapcampos/projeto-final-iot-0571"
LABEL org.opencontainers.image.title="AgroSensors Cloud - 0571"

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# Instalar dependências antes de copiar os fontes aproveita o cache.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN useradd --uid 10001 --user-group --create-home --no-log-init appuser \
    && mkdir -p /app/dados \
    && touch /app/dados/.volume-init \
    && chown -R appuser:appuser /app/dados

COPY api/ ./api/
COPY pipeline/ ./pipeline/
COPY ia/ ./ia/
COPY snapshot/ ./snapshot/

USER appuser
EXPOSE 10000
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 2 api.app:app"]
