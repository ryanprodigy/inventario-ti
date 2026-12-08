"""Verificação de equipamentos parados / sem responsável — automação diária.

Encontra dois problemas que planilha nenhuma mostra sozinha:
  1. Equipamento em estoque há mais de N dias (parado, sem uso).
  2. Equipamento em uso sem usuário responsável cadastrado.
Gera CSV em relatorios/ e registra tudo em log.

Uso:
    python scripts/verificar_parados.py
    python scripts/verificar_parados.py --dias-parado 90
"""
import argparse
import csv
import logging
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal, criar_tabelas  # noqa: E402
from app.models import Equipamento  # noqa: E402

RELATORIOS_DIR = Path(__file__).resolve().parent.parent / "relatorios"


def classificar_parado(equipamento, hoje=None, dias_parado=90):
    """Função pura e testável. Retorna a categoria do problema ou None."""
    hoje = hoje or date.today()
    if equipamento.status == "baixado":
        return None
    if equipamento.status == "em_uso" and equipamento.usuario_id is None:
        return "em_uso_sem_responsavel"
    if equipamento.status == "estoque":
        criado = equipamento.criado_em.date() if isinstance(equipamento.criado_em, datetime) else equipamento.criado_em
        if criado and (hoje - criado).days >= dias_parado:
            return "parado_em_estoque"
    return None


def buscar_problemas(db, dias_parado=90, hoje=None):
    hoje = hoje or date.today()
    problemas = []
    for e in db.query(Equipamento).order_by(Equipamento.numero_patrimonio).all():
        categoria = classificar_parado(e, hoje=hoje, dias_parado=dias_parado)
        if categoria:
            criado = e.criado_em.date() if isinstance(e.criado_em, datetime) else e.criado_em
            problemas.append({
                "numero_patrimonio": e.numero_patrimonio,
                "tipo": e.tipo, "marca": e.marca, "modelo": e.modelo,
                "status": e.status,
                "setor_id": e.setor_id,
                "usuario_id": e.usuario_id,
                "cadastrado_em": criado.isoformat() if criado else "",
                "dias_parado": (hoje - criado).days if criado else "",
                "categoria": categoria,
                "valor_compra": float(e.valor_compra or 0),
            })
    return problemas


def salvar_csv(problemas, saida: Path) -> Path:
    saida.parent.mkdir(parents=True, exist_ok=True)
    campos = ["numero_patrimonio", "tipo", "marca", "modelo", "status", "setor_id", "usuario_id",
              "cadastrado_em", "dias_parado", "categoria", "valor_compra"]
    with saida.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(problemas)
    return saida


def main():
    parser = argparse.ArgumentParser(description="Verifica equipamentos parados ou sem responsável.")
    parser.add_argument("--dias-parado", type=int, default=90, help="Dias em estoque para considerar parado (padrão: 90)")
    parser.add_argument("--saida", default=None)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    log = logging.getLogger("verificar_parados")
    criar_tabelas()
    db = SessionLocal()
    try:
        problemas = buscar_problemas(db, dias_parado=args.dias_parado)
        saida = Path(args.saida) if args.saida else RELATORIOS_DIR / f"equipamentos_parados_{date.today().isoformat()}.csv"
        salvar_csv(problemas, saida)
        parados = sum(1 for p in problemas if p["categoria"] == "parado_em_estoque")
        sem_resp = sum(1 for p in problemas if p["categoria"] == "em_uso_sem_responsavel")
        log.info("Verificação: %d problema(s) — %d parado(s) em estoque, %d em uso sem responsável",
                 len(problemas), parados, sem_resp)
        for p in problemas:
            log.info("  %s — %s %s (%s)", p["numero_patrimonio"], p["marca"], p["modelo"], p["categoria"])
        log.info("CSV salvo em: %s", saida)
        return problemas
    finally:
        db.close()


if __name__ == "__main__":
    main()
