FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    gettext \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libgdk-pixbuf2.0-0 \
    libffi-dev \
    shared-mime-info \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

COPY helpreg/requirements.txt /app/
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

COPY helpreg/helpreg /app/

RUN mkdir -p /app/staticfiles && chown -R appuser:appgroup /app

RUN mkdir -p /app/staticfiles /app/media && chown -R appuser:appgroup /app

USER appuser

EXPOSE 8000

# Команда по умолчанию (будет переопределена в docker-compose для воркеров)
CMD ["gunicorn", "helpreg.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]