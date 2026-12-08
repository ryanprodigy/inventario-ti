"""Entrypoint serverless da Vercel — Inventário de TI.

A Vercel serve tudo num projeto só (sem cartão, plano Hobby):
  - o dashboard estático de frontend/ na raiz (/)
  - a API FastAPI de app/main.py em /api/*

Como funciona (padrão oficial da Vercel para FastAPI — ver
https://vercel.com/templates/python/fastapi-python-boilerplate):
  - Todo arquivo em api/ vira uma Serverless Function. Este arquivo,
    api/index.py, vira a função /api/index.
  - O vercel.json da raiz reescreve /api/:path* para /api/index.py.
    A Vercel preserva o caminho original da requisição ao chamar a
    função, então a app FastAPI recebe /api/dashboard, /api/health
    etc. exatamente como recebe localmente com o uvicorn.
  - O runtime Python da Vercel carrega a app ASGI exportada aqui
    (a variável `app`) — não precisa de Mangum nem de uvicorn/gunicorn.

O sys.path abaixo garante que `app` seja importável tanto na Vercel
(onde a função roda a partir de api/) quanto localmente, ao importar
este módulo para teste: `python -c "from api.index import app"`.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import app  # noqa: E402

__all__ = ["app"]
