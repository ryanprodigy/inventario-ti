"""Alertas de garantia — automação diária.

Classifica cada equipamento com garantia em:
  vencida | vence em 7 dias | vence em 15 dias | vence em 30 dias | ok
Gera um CSV em relatorios/ e registra tudo em log (stdout + arquivo).

Uso:
    python scripts/alertas_garantia.py
    python scripts/alertas_garantia.py --dias 30 --saida relatorios/alertas.csv
    python scripts/alertas_garantia.py --dias 15   # só os mais urgentes
"""
import argparse
import csv
import logging
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal, criar_tabelas  # noqa: E402
from app.models import Equipamento  # noqa: E402

RELATORIOS_DIR = Path(__file__).resolve().parent.parent / "relatorios"


def classificar_garantia(garantia_ate, hoje=None):
    """Função pura e testável. Retorna (categoria, dias_restantes)."""
    hoje = hoje or date.today()
    if garantia_ate is None:
        return "sem_garantia", None
    dias = (garantia_ate - hoje).days
    if dias < 0:
        return "vencida", dias
    if dias <= 7:
        return "vence_7d", dias
    if dias <= 15:
        return "vence_15d", dias
    if dias <= 30:
        return "vence_30d", dias
    return "ok", dias


def buscar_alertas(db, dias=30, hoje=None):
    """Todos os equipamentos (não baixados) com garantia vencida ou vencendo em `dias`."""
    hoje = hoje or date.today()
    equipamentos = (
        db.query(Equipamento)
        .filter(Equipamento.garantia_ate.isnot(None))
        .filter(Equipamento.status != "baixado")
        .order_by(Equipamento.garantia_ate)
        .all()
    )
    alertas = []
    for e in equipamentos:
        categoria, dias_restantes = classificar_garantia(e.garantia_ate, hoje)
        if categoria in ("vencida", "vence_7d", "vence_15d") or (categoria == "vence_30d" and dias >= 30):
            alertas.append({
                "numero_patrimonio": e.numero_patrimonio,
                "tipo": e.tipo, "marca": e.marca, "modelo": e.modelo,
                "status": e.status,
                "garantia_ate": e.garantia_ate.isoformat(),
                "dias_restantes": dias_restantes,
                "categoria": categoria,
                "valor_compra": float(e.valor_compra or 0),
            })
    return alertas


def salvar_csv(alertas, saida: Path) -> Path:
    saida.parent.mkdir(parents=True, exist_ok=True)
    campos = ["numero_patrimonio", "tipo", "marca", "modelo", "status", "garantia_ate", "dias_restantes", "categoria", "valor_compra"]
    with saida.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(alertas)
    return saida


def configurar_log():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    return logging.getLogger("alertas_garantia")


def main():
    parser = argparse.ArgumentParser(description="Gera alertas de garantia vencendo/vencida.")
    parser.add_argument("--dias", type=int, default=30, help="Janela em dias (padrão: 30)")
    parser.add_argument("--saida", default=None, help="Caminho do CSV de saída")
    args = parser.parse_args()

    log = configurar_log()
    criar_tabelas()
    db = SessionLocal()
    try:
        alertas = buscar_alertas(db, dias=args.dias)
        saida = Path(args.saida) if args.saida else RELATORIOS_DIR / f"alertas_garantia_{date.today().isoformat()}.csv"
        salvar_csv(alertas, saida)

        vencidas = sum(1 for a in alertas if a["categoria"] == "vencida")
        urgentes = sum(1 for a in alertas if a["categoria"] == "vence_7d")
        log.info("Alertas de garantia: %d no total — %d vencida(s), %d vencendo em 7 dias", len(alertas), vencidas, urgentes)
        for a in alertas:
            log.info("  %s — %s %s (%s), garantia até %s (%d dias)",
                     a["numero_patrimonio"], a["marca"], a["modelo"], a["categoria"], a["garantia_ate"], a["dias_restantes"])
        log.info("CSV salvo em: %s", saida)
        return alertas
    finally:
        db.close()


if __name__ == "__main__":
    main()
