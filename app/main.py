"""API FastAPI — Inventário de TI.

Rode: uvicorn app.main:app --reload
Docs:  http://localhost:8000/docs
"""
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import criar_tabelas, get_db

app = FastAPI(title="Inventário de TI", version="1.0.0")

# Dashboard estático (frontend/index.html) abre de file:// — libera CORS p/ uso local.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup():
    # Na Vercel (serverless, filesystem só de leitura) sem DATABASE_URL,
    # criar o SQLite local falharia e derrubaria a função inteira.
    # A criação das tabelas é importante, mas não pode impedir a API de
    # responder — sem banco, os endpoints retornam o erro do banco.
    try:
        criar_tabelas()
    except Exception as exc:  # noqa: BLE001 - startup não pode derrubar a API
        print(f"Aviso: não foi possível criar as tabelas na inicialização: {exc}")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/health")
def health_api():
    """Mesmo health check, sob o prefixo /api — usado no deploy Vercel."""
    return {"status": "ok"}


# ------------------------------------------------------------------ helpers
def _get_ou_404(db: Session, modelo, id_: int, nome: str):
    obj = db.get(modelo, id_)
    if not obj:
        raise HTTPException(status_code=404, detail=f"{nome} {id_} não encontrado(a)")
    return obj


def _salvar(db: Session, obj):
    """Commit com mensagem amigável para patrimônio/serial/e-mail duplicado."""
    db.add(obj)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Registro duplicado: patrimônio, serial ou e-mail já existe.")
    db.refresh(obj)
    return obj


# ------------------------------------------------------------------ setores
@app.get("/api/setores", response_model=list[schemas.SetorOut])
def listar_setores(db: Session = Depends(get_db)):
    return db.query(models.Setor).order_by(models.Setor.nome).all()


@app.post("/api/setores", response_model=schemas.SetorOut, status_code=201)
def criar_setor(dados: schemas.SetorCreate, db: Session = Depends(get_db)):
    return _salvar(db, models.Setor(**dados.model_dump()))


# ------------------------------------------------------------------ usuários
@app.get("/api/usuarios", response_model=list[schemas.UsuarioOut])
def listar_usuarios(setor_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(models.Usuario)
    if setor_id:
        q = q.filter(models.Usuario.setor_id == setor_id)
    return q.order_by(models.Usuario.nome).all()


@app.post("/api/usuarios", response_model=schemas.UsuarioOut, status_code=201)
def criar_usuario(dados: schemas.UsuarioCreate, db: Session = Depends(get_db)):
    if dados.setor_id:
        _get_ou_404(db, models.Setor, dados.setor_id, "Setor")
    return _salvar(db, models.Usuario(**dados.model_dump()))


# -------------------------------------------------------------- equipamentos
@app.get("/api/equipamentos", response_model=list[schemas.EquipamentoOut])
def listar_equipamentos(
    status: str | None = None,
    setor_id: int | None = None,
    tipo: str | None = None,
    busca: str | None = Query(default=None, description="Busca por patrimônio, serial, marca ou modelo"),
    db: Session = Depends(get_db),
):
    q = db.query(models.Equipamento)
    if status:
        q = q.filter(models.Equipamento.status == status)
    if setor_id:
        q = q.filter(models.Equipamento.setor_id == setor_id)
    if tipo:
        q = q.filter(models.Equipamento.tipo == tipo)
    if busca:
        termo = f"%{busca}%"
        q = q.filter(
            or_(
                models.Equipamento.numero_patrimonio.ilike(termo),
                models.Equipamento.serial.ilike(termo),
                models.Equipamento.marca.ilike(termo),
                models.Equipamento.modelo.ilike(termo),
            )
        )
    return q.order_by(models.Equipamento.numero_patrimonio).all()


@app.get("/api/equipamentos/{equipamento_id}", response_model=schemas.EquipamentoOut)
def obter_equipamento(equipamento_id: int, db: Session = Depends(get_db)):
    return _get_ou_404(db, models.Equipamento, equipamento_id, "Equipamento")


@app.post("/api/equipamentos", response_model=schemas.EquipamentoOut, status_code=201)
def criar_equipamento(dados: schemas.EquipamentoCreate, db: Session = Depends(get_db)):
    if dados.setor_id:
        _get_ou_404(db, models.Setor, dados.setor_id, "Setor")
    if dados.usuario_id:
        _get_ou_404(db, models.Usuario, dados.usuario_id, "Usuário")
    return _salvar(db, models.Equipamento(**dados.model_dump()))


@app.put("/api/equipamentos/{equipamento_id}", response_model=schemas.EquipamentoOut)
def atualizar_equipamento(equipamento_id: int, dados: schemas.EquipamentoUpdate, db: Session = Depends(get_db)):
    equip = _get_ou_404(db, models.Equipamento, equipamento_id, "Equipamento")
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        setattr(equip, campo, valor)
    return _salvar(db, equip)


@app.delete("/api/equipamentos/{equipamento_id}", status_code=204)
def excluir_equipamento(equipamento_id: int, db: Session = Depends(get_db)):
    equip = _get_ou_404(db, models.Equipamento, equipamento_id, "Equipamento")
    if equip.movimentacoes or equip.manutencoes:
        raise HTTPException(
            status_code=400,
            detail="Equipamento tem movimentações ou manutenções registradas. "
            "Faça uma baixa via POST /api/movimentacoes em vez de excluir.",
        )
    db.delete(equip)
    db.commit()
    return None


# ------------------------------------------------------------- movimentações
@app.get("/api/movimentacoes", response_model=list[schemas.MovimentacaoOut])
def listar_movimentacoes(equipamento_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(models.Movimentacao)
    if equipamento_id:
        q = q.filter(models.Movimentacao.equipamento_id == equipamento_id)
    return q.order_by(models.Movimentacao.data.desc()).all()


@app.post("/api/movimentacoes", response_model=schemas.MovimentacaoOut, status_code=201)
def criar_movimentacao(dados: schemas.MovimentacaoCreate, db: Session = Depends(get_db)):
    equip = _get_ou_404(db, models.Equipamento, dados.equipamento_id, "Equipamento")
    mov = models.Movimentacao(**dados.model_dump())
    db.add(mov)
    # Efeito colateral intencional: a movimentação atualiza o equipamento.
    if dados.tipo == "baixa":
        equip.status = "baixado"
    elif dados.tipo in ("transferencia", "emprestimo", "devolucao"):
        if dados.destino_setor_id:
            equip.setor_id = dados.destino_setor_id
        equip.status = "em_uso"
    elif dados.tipo == "entrada":
        equip.status = "estoque"
        if dados.destino_setor_id:
            equip.setor_id = dados.destino_setor_id
    db.commit()
    db.refresh(mov)
    return mov


# --------------------------------------------------------------- manutenções
@app.get("/api/manutencoes", response_model=list[schemas.ManutencaoOut])
def listar_manutencoes(equipamento_id: int | None = None, status: str | None = None, db: Session = Depends(get_db)):
    q = db.query(models.Manutencao)
    if equipamento_id:
        q = q.filter(models.Manutencao.equipamento_id == equipamento_id)
    if status:
        q = q.filter(models.Manutencao.status == status)
    return q.order_by(models.Manutencao.data_inicio.desc()).all()


@app.post("/api/manutencoes", response_model=schemas.ManutencaoOut, status_code=201)
def criar_manutencao(dados: schemas.ManutencaoCreate, db: Session = Depends(get_db)):
    _get_ou_404(db, models.Equipamento, dados.equipamento_id, "Equipamento")
    return _salvar(db, models.Manutencao(**dados.model_dump()))


# ------------------------------------------- equipamentos parados / sem responsável
@app.get("/api/dashboard/parados", response_model=list[schemas.EquipamentoOut])
def equipamentos_parados(dias_parado: int = 90, db: Session = Depends(get_db)):
    """Em estoque há mais de `dias_parado` dias ou em uso sem responsável.

    Mesma regra do script scripts/verificar_parados.py — a API expõe
    o resultado da automação para o dashboard.
    """
    from scripts.verificar_parados import classificar_parado

    hoje = date.today()
    resultado = [
        e for e in db.query(models.Equipamento).order_by(models.Equipamento.numero_patrimonio).all()
        if classificar_parado(e, hoje=hoje, dias_parado=dias_parado)
    ]
    return resultado


# ----------------------------------------------------------------- dashboard
@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db)):
    hoje = date.today()
    limite = hoje + timedelta(days=30)

    por_status = dict(
        db.query(models.Equipamento.status, func.count(models.Equipamento.id))
        .group_by(models.Equipamento.status)
        .all()
    )
    por_setor = [
        {"setor": nome or "Sem setor", "total": total}
        for nome, total in db.query(models.Setor.nome, func.count(models.Equipamento.id))
        .outerjoin(models.Equipamento, models.Equipamento.setor_id == models.Setor.id)
        .group_by(models.Setor.nome)
        .order_by(func.count(models.Equipamento.id).desc())
        .all()
    ]
    valor_total = db.query(func.coalesce(func.sum(models.Equipamento.valor_compra), 0)).scalar()
    garantias_vencendo = (
        db.query(models.Equipamento)
        .filter(models.Equipamento.garantia_ate.isnot(None))
        .filter(models.Equipamento.garantia_ate <= limite)
        .filter(models.Equipamento.status != "baixado")
        .order_by(models.Equipamento.garantia_ate)
        .all()
    )
    manutencoes_abertas = db.query(func.count(models.Manutencao.id)).filter(
        models.Manutencao.status.in_(("aberta", "em_andamento"))
    ).scalar()

    return {
        "total_equipamentos": db.query(func.count(models.Equipamento.id)).scalar(),
        "por_status": por_status,
        "por_setor": por_setor,
        "valor_total_patrimonio": float(valor_total or 0),
        "manutencoes_abertas": manutencoes_abertas,
        "garantias_vencendo_30d": len(garantias_vencendo),
        "garantias_vencendo": [
            {
                "id": e.id,
                "numero_patrimonio": e.numero_patrimonio,
                "marca": e.marca,
                "modelo": e.modelo,
                "garantia_ate": e.garantia_ate.isoformat() if e.garantia_ate else None,
                "dias_restantes": (e.garantia_ate - hoje).days if e.garantia_ate else None,
            }
            for e in garantias_vencendo
        ],
    }


@app.get("/api/dashboard/garantias-vencendo", response_model=list[schemas.EquipamentoOut])
def garantias_vencendo(dias: int = 30, db: Session = Depends(get_db)):
    limite = date.today() + timedelta(days=dias)
    return (
        db.query(models.Equipamento)
        .filter(models.Equipamento.garantia_ate.isnot(None))
        .filter(models.Equipamento.garantia_ate <= limite)
        .filter(models.Equipamento.status != "baixado")
        .order_by(models.Equipamento.garantia_ate)
        .all()
    )


# Dashboard estático servido pela própria API, no mesmo domínio:
# "/" abre frontend/index.html e "/config.js" vem da mesma pasta.
# O mount fica por último para as rotas /api/* e /docs terem prioridade.
# Na Vercel, o preset FastAPI detecta app/main.py e roteia tudo para cá,
# sem rewrites no vercel.json (rewrites quebravam o caminho original).
_FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if _FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIR), html=True), name="frontend")
