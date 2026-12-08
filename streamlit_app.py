"""Inventário de TI — versão Streamlit (a mais fácil de colocar no ar).

Deploy no Streamlit Cloud (grátis, sem cartão, sem roteamento):
  1. Abra https://share.streamlit.io e conecte o GitHub.
  2. Escolha o repositório ryanprodigy/inventario-ti, branch main,
     arquivo streamlit_app.py.
  3. Em "Advanced settings > Secrets", cole:
         DATABASE_URL = "postgresql://postgres:SUA_SENHA@aws-1-us-east-2.pooler.supabase.com:6543/postgres"
     (a mesma URL do Supabase; nunca commite a senha no repo.)
  4. Deploy. O app lê o MESMO banco Postgres do Supabase que a API
     FastAPI usa — os 10 equipamentos do seed.sql aparecem aqui.

Local (sem Supabase): sem DATABASE_URL o app usa SQLite local
(inventario.db) e dá para testar com `python seed.py` antes.
Rode:  streamlit run streamlit_app.py
"""
import os
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st

# --- 1. DATABASE_URL: Secrets do Streamlit Cloud primeiro, depois ambiente.
# Precisa ser resolvida ANTES de importar app.database, que lê a variável
# na importação e cria o engine.
FONTE_BANCO = "SQLite local (demonstração)"


def _resolver_database_url():
    global FONTE_BANCO
    try:
        url = st.secrets.get("DATABASE_URL")  # Streamlit Cloud
        if url:
            FONTE_BANCO = "Supabase (PostgreSQL)"
            return url
    except Exception:
        pass  # sem arquivo de secrets — normal no uso local
    url = os.getenv("DATABASE_URL")
    if url:
        FONTE_BANCO = "Supabase (PostgreSQL)" if url.startswith("postgresql") else "SQLite local"
        return url
    return None


_DATABASE_URL = _resolver_database_url()
if _DATABASE_URL:
    os.environ["DATABASE_URL"] = _DATABASE_URL

from sqlalchemy import func  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402

from app.database import SessionLocal, criar_tabelas  # noqa: E402
from app.models import STATUS_EQUIPAMENTO, TIPOS_EQUIPAMENTO, Equipamento, Setor, Usuario  # noqa: E402

STATUS_LABEL = {"em_uso": "Em uso", "estoque": "Em estoque", "manutencao": "Em manutenção", "baixado": "Baixado"}

st.set_page_config(page_title="Inventário de TI", page_icon="💻", layout="wide")
st.title("💻 Inventário de TI")
st.caption("Python · Automação · Banco de Dados — Ryan Araújo | Banco: " + FONTE_BANCO)

try:
    criar_tabelas()
except Exception as exc:  # banco fora do ar / URL errada: mostra o erro, não quebra em branco
    st.error(f"Não consegui conectar ao banco de dados: {exc}")
    st.info("No Streamlit Cloud, confira o Secret DATABASE_URL em Settings > Secrets. "
            "Localmente, rode com DATABASE_URL no ambiente ou deixe sem nada para usar o SQLite.")
    st.stop()


def carregar():
    db = SessionLocal()
    try:
        equipamentos = db.query(Equipamento).order_by(Equipamento.numero_patrimonio).all()
        setores = db.query(Setor).order_by(Setor.nome).all()
        usuarios = db.query(Usuario).order_by(Usuario.nome).all()
        # Copia os dados para fora da sessão (evita DetachedInstanceError)
        dados = [
            {
                "Patrimônio": e.numero_patrimonio,
                "Tipo": e.tipo,
                "Marca": e.marca,
                "Modelo": e.modelo,
                "Setor": next((s.nome for s in setores if s.id == e.setor_id), "—"),
                "Responsável": next((u.nome for u in usuarios if u.id == e.usuario_id), "—"),
                "Status": STATUS_LABEL.get(e.status, e.status),
                "Valor (R$)": float(e.valor_compra or 0),
                "Garantia até": e.garantia_ate.isoformat() if e.garantia_ate else "—",
                "_status": e.status,
                "_setor": next((s.nome for s in setores if s.id == e.setor_id), "—"),
            }
            for e in equipamentos
        ]
        return dados, setores, usuarios
    finally:
        db.close()


dados, setores, usuarios = carregar()

# --- 2. Dashboard: totais ---
total = len(dados)
valor_total = sum(d["Valor (R$)"] for d in dados)
em_uso = sum(1 for d in dados if d["_status"] == "em_uso")
hoje = date.today()
vencendo = sum(
    1 for d in dados
    if d["Garantia até"] != "—" and date.fromisoformat(d["Garantia até"]) <= hoje + timedelta(days=30)
    and d["_status"] != "baixado"
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Equipamentos", total)
c2.metric("Valor total do patrimônio", f"R$ {valor_total:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
c3.metric("Em uso", em_uso)
c4.metric("Garantias vencendo em 30 dias", vencendo)

# Por setor e por status
col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Por setor")
    por_setor = {}
    for d in dados:
        por_setor[d["_setor"]] = por_setor.get(d["_setor"], 0) + 1
    if por_setor:
        st.bar_chart(por_setor)
    else:
        st.info("Nenhum equipamento cadastrado ainda.")
with col_b:
    st.subheader("Por status")
    por_status = {}
    for d in dados:
        por_status[STATUS_LABEL.get(d["_status"], d["_status"])] = por_status.get(STATUS_LABEL.get(d["_status"], d["_status"]), 0) + 1
    if por_status:
        st.bar_chart(por_status)
    else:
        st.info("Nenhum equipamento cadastrado ainda.")

# --- 3. Tabela com busca e filtro ---
st.subheader("Equipamentos")
busca = st.text_input("🔍 Buscar por nome, patrimônio ou setor", placeholder="Ex.: TI-0001, Dell, Latitude...")
filtro_status = st.selectbox("Filtrar por status", ["Todos"] + list(STATUS_LABEL.values()))

filtrados = dados
if busca:
    termo = busca.strip().lower()
    filtrados = [d for d in filtrados if termo in d["Patrimônio"].lower()
                 or termo in d["Marca"].lower() or termo in d["Modelo"].lower()
                 or termo in d["_setor"].lower()]
if filtro_status != "Todos":
    filtrados = [d for d in filtrados if d["Status"] == filtro_status]

if filtrados:
    st.dataframe(
        [{k: v for k, v in d.items() if not k.startswith("_")} for d in filtrados],
        width="stretch", hide_index=True,
    )
else:
    st.info("Nenhum equipamento encontrado com esses filtros.")

# --- 4. Cadastro (persiste no Postgres) ---
st.subheader("Cadastrar novo equipamento")
with st.form("cadastrar_equipamento", clear_on_submit=True):
    col1, col2 = st.columns(2)
    with col1:
        patrimonio = st.text_input("Patrimônio *", placeholder="Ex.: TI-0016")
        marca = st.text_input("Marca *", placeholder="Ex.: Dell")
        modelo = st.text_input("Modelo / nome *", placeholder="Ex.: Latitude 3440")
        tipo = st.selectbox("Tipo *", list(TIPOS_EQUIPAMENTO))
        serial = st.text_input("Serial", placeholder="Opcional")
    with col2:
        setor_nome = st.selectbox("Setor", ["—"] + [s.nome for s in setores])
        responsavel_nome = st.selectbox("Responsável", ["—"] + [u.nome for u in usuarios])
        status = st.selectbox("Status", list(STATUS_LABEL.keys()), format_func=lambda s: STATUS_LABEL[s])
        valor = st.number_input("Valor de compra (R$)", min_value=0.0, step=100.0, format="%.2f")
        data_compra = st.date_input("Data da compra", value=None)
        garantia_ate = st.date_input("Garantia até", value=None)
    observacoes = st.text_area("Observações", placeholder="Opcional")
    enviar = st.form_submit_button("Salvar equipamento")

if enviar:
    if not patrimonio.strip() or not marca.strip() or not modelo.strip():
        st.error("Preencha patrimônio, marca e modelo.")
    else:
        db = SessionLocal()
        try:
            setor_id = next((s.id for s in setores if s.nome == setor_nome), None) if setor_nome != "—" else None
            usuario_id = next((u.id for u in usuarios if u.nome == responsavel_nome), None) if responsavel_nome != "—" else None
            db.add(Equipamento(
                tipo=tipo, marca=marca.strip(), modelo=modelo.strip(),
                numero_patrimonio=patrimonio.strip().upper(),
                serial=serial.strip() or None,
                setor_id=setor_id, usuario_id=usuario_id, status=status,
                data_compra=data_compra, garantia_ate=garantia_ate,
                valor_compra=Decimal(str(valor)), observacoes=observacoes.strip() or None,
            ))
            db.commit()
            st.success(f"Equipamento {patrimonio.strip().upper()} salvo no banco! ✅")
            st.rerun()
        except IntegrityError:
            db.rollback()
            st.error("Já existe um equipamento com esse patrimônio ou serial.")
        except Exception as exc:
            db.rollback()
            st.error(f"Erro ao salvar: {exc}")
        finally:
            db.close()

st.divider()
st.caption("Dados de exemplo: empresa fictícia (seed.sql — 10 equipamentos no Supabase). "
           "API FastAPI do mesmo projeto continua em app/main.py; este app é só a vitrine ao vivo mais simples.")
