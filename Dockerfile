FROM node:24-bookworm-slim AS frontend-build

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build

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
COPY --from=frontend-build /app/dashboard/static/dashboard/insights/ ./dashboard/static/dashboard/insights/
COPY core/ ./core/

USER appuser

RUN DJANGO_SECRET_KEY=collectstatic-build-only python manage.py collectstatic --noinput

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "jobintel.wsgi:application"]