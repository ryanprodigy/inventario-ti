"""Relatório mensal automático.

Resume o mês: entradas, transferências, baixas, manutenções (quantidade e custo),
novos equipamentos e valor total do patrimônio. Gera CSV em relatorios/.

Uso:
    python scripts/relatorio_mensal.py            # mês atual
    python scripts/relatorio_mensal.py --mes 2026-12
"""
import argparse
import csv
import logging
import sys
from calendar import monthrange
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal, criar_tabelas  # noqa: E402
from app.models import Equipamento, Manutencao, Movimentacao  # noqa: E402
from sqlalchemy import func  # noqa: E402

RELATORIOS_DIR = Path(__file__).resolve().parent.parent / "relatorios"


def periodo_mes(mes: str):
    """'2026-12' -> (1º dia, último dia). Valida o formato."""
    ano, mes_num = (int(p) for p in mes.split("-"))
    return date(ano, mes_num, 1), date(ano, mes_num, monthrange(ano, mes_num)[1])


def gerar_resumo(db, mes: str):
    inicio, fim = periodo_mes(mes)
    inicio_dt, fim_dt = datetime(inicio.year, inicio.month, inicio.day), datetime(fim.year, fim.month, fim.day, 23, 59, 59)

    por_tipo_mov = dict(
        db.query(Movimentacao.tipo, func.count(Movimentacao.id))
        .filter(Movimentacao.data >= inicio_dt, Movimentacao.data <= fim_dt)
        .group_by(Movimentacao.tipo).all()
    )
    manut_qtd, manut_custo = db.query(func.count(Manutencao.id), func.coalesce(func.sum(Manutencao.custo), 0)).filter(
        Manutencao.data_inicio >= inicio, Manutencao.data_inicio <= fim).one()
    novos = db.query(func.count(Equipamento.id)).filter(
        Equipamento.criado_em >= inicio_dt, Equipamento.criado_em <= fim_dt).scalar()
    valor_total = db.query(func.coalesce(func.sum(Equipamento.valor_compra), 0)).scalar()

    return {
        "mes": mes,
        "entradas": por_tipo_mov.get("entrada", 0),
        "transferencias": por_tipo_mov.get("transferencia", 0),
        "emprestimos": por_tipo_mov.get("emprestimo", 0),
        "devolucoes": por_tipo_mov.get("devolucao", 0),
        "baixas": por_tipo_mov.get("baixa", 0),
        "manutencoes": int(manut_qtd or 0),
        "custo_manutencoes": float(manut_custo or 0),
        "equipamentos_novos": int(novos or 0),
        "valor_total_patrimonio": float(valor_total or 0),
    }


def salvar_csv(resumo, saida: Path) -> Path:
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(resumo.keys()))
        writer.writeheader()
        writer.writerow(resumo)
    return saida


def main():
    parser = argparse.ArgumentParser(description="Gera o relatório mensal do inventário.")
    parser.add_argument("--mes", default=date.today().strftime("%Y-%m"), help="Mês no formato AAAA-MM (padrão: mês atual)")
    parser.add_argument("--saida", default=None)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    log = logging.getLogger("relatorio_mensal")
    criar_tabelas()
    db = SessionLocal()
    try:
        resumo = gerar_resumo(db, args.mes)
        saida = Path(args.saida) if args.saida else RELATORIOS_DIR / f"relatorio_{args.mes}.csv"
        salvar_csv(resumo, saida)
        log.info("Relatório %s: %d entradas, %d baixas, %d manutenções (R$ %.2f), %d novos equipamentos",
                 args.mes, resumo["entradas"], resumo["baixas"], resumo["manutencoes"],
                 resumo["custo_manutencoes"], resumo["equipamentos_novos"])
        log.info("Valor total do patrimônio: R$ %.2f | CSV salvo em: %s", resumo["valor_total_patrimonio"], saida)
        return resumo
    finally:
        db.close()


if __name__ == "__main__":
    main()
