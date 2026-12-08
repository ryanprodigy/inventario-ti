"""Modelos SQLAlchemy — espelham schema.sql (PostgreSQL).

Os mesmos modelos servem para SQLite (dev) e PostgreSQL (prod).
"""
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

TIPOS_EQUIPAMENTO = ("pc", "notebook", "monitor", "impressora", "celular", "tablet", "servidor", "periferico", "outro")
STATUS_EQUIPAMENTO = ("em_uso", "estoque", "manutencao", "baixado")
TIPOS_MOVIMENTACAO = ("entrada", "transferencia", "emprestimo", "devolucao", "baixa")
TIPOS_MANUTENCAO = ("preventiva", "corretiva", "upgrade")
STATUS_MANUTENCAO = ("aberta", "em_andamento", "concluida", "cancelada")


class Setor(Base):
    __tablename__ = "setores"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text)
    responsavel: Mapped[str | None] = mapped_column(String(150))
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    usuarios: Mapped[list["Usuario"]] = relationship("Usuario", back_populates="setor")
    equipamentos: Mapped[list["Equipamento"]] = relationship("Equipamento", back_populates="setor")


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    cargo: Mapped[str | None] = mapped_column(String(100))
    setor_id: Mapped[int | None] = mapped_column(ForeignKey("setores.id", ondelete="SET NULL"))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    setor: Mapped[Setor | None] = relationship("Setor", back_populates="usuarios")
    equipamentos: Mapped[list["Equipamento"]] = relationship("Equipamento", back_populates="usuario")


class Equipamento(Base):
    __tablename__ = "equipamentos"
    __table_args__ = (
        UniqueConstraint("numero_patrimonio", name="uq_equip_patrimonio"),
        UniqueConstraint("serial", name="uq_equip_serial"),
        CheckConstraint(f"tipo IN {TIPOS_EQUIPAMENTO}", name="ck_equip_tipo"),
        CheckConstraint(f"status IN {STATUS_EQUIPAMENTO}", name="ck_equip_status"),
        CheckConstraint("valor_compra >= 0", name="ck_equip_valor"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tipo: Mapped[str] = mapped_column(String(30), nullable=False)
    marca: Mapped[str] = mapped_column(String(100), nullable=False)
    modelo: Mapped[str] = mapped_column(String(150), nullable=False)
    numero_patrimonio: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    serial: Mapped[str | None] = mapped_column(String(100), unique=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id", ondelete="SET NULL"))
    setor_id: Mapped[int | None] = mapped_column(ForeignKey("setores.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(20), default="estoque", nullable=False)
    data_compra: Mapped[date | None] = mapped_column(Date)
    garantia_ate: Mapped[date | None] = mapped_column(Date)
    valor_compra: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    observacoes: Mapped[str | None] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    usuario: Mapped[Usuario | None] = relationship("Usuario", back_populates="equipamentos")
    setor: Mapped[Setor | None] = relationship("Setor", back_populates="equipamentos")
    movimentacoes: Mapped[list["Movimentacao"]] = relationship("Movimentacao", back_populates="equipamento")
    manutencoes: Mapped[list["Manutencao"]] = relationship("Manutencao", back_populates="equipamento")


class Movimentacao(Base):
    __tablename__ = "movimentacoes"
    __table_args__ = (CheckConstraint(f"tipo IN {TIPOS_MOVIMENTACAO}", name="ck_mov_tipo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    equipamento_id: Mapped[int] = mapped_column(ForeignKey("equipamentos.id", ondelete="RESTRICT"), nullable=False)
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    origem_setor_id: Mapped[int | None] = mapped_column(ForeignKey("setores.id", ondelete="SET NULL"))
    destino_setor_id: Mapped[int | None] = mapped_column(ForeignKey("setores.id", ondelete="SET NULL"))
    usuario_responsavel_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id", ondelete="SET NULL"))
    data: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    motivo: Mapped[str | None] = mapped_column(String(200))
    observacoes: Mapped[str | None] = mapped_column(Text)

    equipamento: Mapped[Equipamento] = relationship("Equipamento", back_populates="movimentacoes")


class Manutencao(Base):
    __tablename__ = "manutencoes"
    __table_args__ = (
        CheckConstraint(f"tipo IN {TIPOS_MANUTENCAO}", name="ck_man_tipo"),
        CheckConstraint(f"status IN {STATUS_MANUTENCAO}", name="ck_man_status"),
        CheckConstraint("custo >= 0", name="ck_man_custo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    equipamento_id: Mapped[int] = mapped_column(ForeignKey("equipamentos.id", ondelete="RESTRICT"), nullable=False)
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    custo: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    data_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    data_fim: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="aberta", nullable=False)
    tecnico_responsavel: Mapped[str | None] = mapped_column(String(150))
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    equipamento: Mapped[Equipamento] = relationship("Equipamento", back_populates="manutencoes")
