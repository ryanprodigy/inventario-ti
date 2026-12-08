"""Schemas Pydantic — validação de entrada/saída da API."""
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models import STATUS_EQUIPAMENTO, TIPOS_EQUIPAMENTO


# ---------- Setores ----------
class SetorCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=100)
    descricao: str | None = None
    responsavel: str | None = None


class SetorOut(SetorCreate):
    id: int
    criado_em: datetime

    model_config = {"from_attributes": True}


# ---------- Usuários ----------
class UsuarioCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=150)
    email: EmailStr
    cargo: str | None = None
    setor_id: int | None = None
    ativo: bool = True


class UsuarioOut(UsuarioCreate):
    id: int
    criado_em: datetime

    model_config = {"from_attributes": True}


# ---------- Equipamentos ----------
class EquipamentoCreate(BaseModel):
    tipo: str
    marca: str = Field(min_length=1, max_length=100)
    modelo: str = Field(min_length=1, max_length=150)
    numero_patrimonio: str = Field(min_length=1, max_length=50)
    serial: str | None = None
    usuario_id: int | None = None
    setor_id: int | None = None
    status: str = "estoque"
    data_compra: date | None = None
    garantia_ate: date | None = None
    valor_compra: Decimal = Decimal("0")
    observacoes: str | None = None

    @field_validator("tipo")
    @classmethod
    def validar_tipo(cls, v: str) -> str:
        if v not in TIPOS_EQUIPAMENTO:
            raise ValueError(f"tipo inválido. Use um de: {', '.join(TIPOS_EQUIPAMENTO)}")
        return v

    @field_validator("status")
    @classmethod
    def validar_status(cls, v: str) -> str:
        if v not in STATUS_EQUIPAMENTO:
            raise ValueError(f"status inválido. Use um de: {', '.join(STATUS_EQUIPAMENTO)}")
        return v

    @field_validator("valor_compra")
    @classmethod
    def validar_valor(cls, v: Decimal) -> Decimal:
        if v < 0:
            raise ValueError("valor_compra não pode ser negativo")
        return v


class EquipamentoUpdate(BaseModel):
    """Atualização parcial: só os campos enviados são alterados."""

    tipo: str | None = None
    marca: str | None = None
    modelo: str | None = None
    serial: str | None = None
    usuario_id: int | None = None
    setor_id: int | None = None
    status: str | None = None
    data_compra: date | None = None
    garantia_ate: date | None = None
    valor_compra: Decimal | None = None
    observacoes: str | None = None


class EquipamentoOut(BaseModel):
    id: int
    tipo: str
    marca: str
    modelo: str
    numero_patrimonio: str
    serial: str | None
    usuario_id: int | None
    setor_id: int | None
    status: str
    data_compra: date | None
    garantia_ate: date | None
    valor_compra: Decimal
    observacoes: str | None
    criado_em: datetime
    atualizado_em: datetime

    model_config = {"from_attributes": True}


# ---------- Movimentações ----------
class MovimentacaoCreate(BaseModel):
    equipamento_id: int
    tipo: str  # entrada | transferencia | emprestimo | devolucao | baixa
    origem_setor_id: int | None = None
    destino_setor_id: int | None = None
    usuario_responsavel_id: int | None = None
    motivo: str | None = None
    observacoes: str | None = None


class MovimentacaoOut(MovimentacaoCreate):
    id: int
    data: datetime

    model_config = {"from_attributes": True}


# ---------- Manutenções ----------
class ManutencaoCreate(BaseModel):
    equipamento_id: int
    tipo: str  # preventiva | corretiva | upgrade
    descricao: str = Field(min_length=3)
    custo: Decimal = Decimal("0")
    data_inicio: date
    data_fim: date | None = None
    status: str = "aberta"
    tecnico_responsavel: str | None = None


class ManutencaoOut(ManutencaoCreate):
    id: int
    criado_em: datetime

    model_config = {"from_attributes": True}
