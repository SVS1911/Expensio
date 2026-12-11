
# Stage 1: Build React frontend
FROM node:22-alpine AS frontend

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY index.html ./
COPY vite.config.js ./
COPY src ./src
COPY css ./css
COPY public ./public

RUN npm run build


# Stage 2: Run FastAPI backend
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server ./server
COPY scripts ./scripts

COPY --from=frontend /app/dist ./dist

ENV PYTHONUNBUFFERED=1

CMD ["sh", "-c", "uvicorn server.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
