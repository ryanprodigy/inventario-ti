"""Conexão com o banco.

Lê DATABASE_URL do ambiente / .env. Sem ela, usa SQLite local
(inventario.db) — assim o projeto roda sem configurar PostgreSQL.
Com DATABASE_URL=postgresql://... usa PostgreSQL/Supabase.
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./inventario.db")

# O Supabase entrega a URL como postgresql://... — nesse formato o
# SQLAlchemy tentaria usar o driver psycopg2, que não está instalado.
# O projeto usa psycopg (v3), então o prefixo é ajustado sozinho para
# postgresql+psycopg://. A URL pode ser colada como o Supabase mostra.
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgresql://"):]

# SQLite precisa de connect_args; PostgreSQL não aceita esse argumento.
_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=_connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Dependência do FastAPI: abre e fecha uma sessão por requisição."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def criar_tabelas():
    """Cria as tabelas a partir dos modelos (se ainda não existirem)."""
    # Import aqui para evitar import circular (models importa Base daqui).
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def caminho_banco_sqlite() -> Path | None:
    if DATABASE_URL.startswith("sqlite:///"):
        return Path(DATABASE_URL.replace("sqlite:///", "")).resolve()
    return None
