FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt requirements-container.txt ./
RUN python -m pip install --no-cache-dir -r requirements-container.txt

RUN useradd --create-home --uid 10001 appuser \ 
    && chown appuser /app

COPY manage.py ./
COPY jobintel/ ./jobintel
COPY dashboard/ ./dashboard
COPY core/ ./core/

USER appuser

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "jobintel.wsgi:application"]