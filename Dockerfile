# Dockerfile — API FastAPI do Inventário de TI
# Uso local (com SQLite, só para testar a imagem):
#   docker build -t inventario-ti .
#   docker run --rm -p 8000:8000 inventario-ti
# Uso em produção: a plataforma injeta $PORT e DATABASE_URL (PostgreSQL/Supabase).
# O Render usa o render.yaml (sem Docker); este Dockerfile serve para
# Render com Docker, Fly.io, Railway ou qualquer host de containers.
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# $PORT é injetado pela plataforma; localmente, cai para 8000.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
