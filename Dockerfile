FROM node:22-alpine AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app/ ./app/
COPY backend/alembic/ ./alembic/
COPY backend/alembic.ini ./alembic.ini
COPY --from=frontend /build/dist/ ./static/
ENV REDIS_URL="" PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["sh", "-c", "unset REDIS_URL && alembic upgrade head && exec uvicorn app.main:factory --factory --host 0.0.0.0 --port ${PORT:-8000}"]