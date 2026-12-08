"""Motor de automações — roda todas as rotinas diárias em sequência, com log.

Este é o coração do pilar Automação: um único comando executa
  1. alertas de garantia (vencidas + vencendo em 30 dias)
  2. verificação de equipamentos parados / sem responsável
  3. relatório mensal (só no dia 1º de cada mês, ou com --relatorio-mensal)
e registra cada passo em log — no terminal e em relatorios/automacoes.log.

Uso:
    python scripts/motor_automacoes.py                 # rotina diária
    python scripts/motor_automacoes.py --relatorio-mensal
    python scripts/motor_automacoes.py --dias-parado 60

Agendamento (cron — todo dia às 8h):
    0 8 * * * cd /caminho/inventario-ti && /caminho/.venv/bin/python scripts/motor_automacoes.py >> relatorios/automacoes.log 2>&1

Agendamento (Windows — Agendador de Tarefas):
    crie uma tarefa diária às 8h executando:
    python scripts/motor_automacoes.py
    com "Iniciar em" = pasta do projeto.
"""
import argparse
import logging
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal, criar_tabelas  # noqa: E402
from scripts.alertas_garantia import buscar_alertas, salvar_csv as salvar_alertas  # noqa: E402
from scripts.relatorio_mensal import gerar_resumo, salvar_csv as salvar_relatorio  # noqa: E402
from scripts.verificar_parados import buscar_problemas, salvar_csv as salvar_parados  # noqa: E402

BASE_DIR = Path(__file__).resolve().parent.parent
RELATORIOS_DIR = BASE_DIR / "relatorios"
LOG_FILE = RELATORIOS_DIR / "automacoes.log"


def configurar_log():
    RELATORIOS_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(LOG_FILE, encoding="utf-8")],
    )
    return logging.getLogger("motor_automacoes")


def rodar(dias_parado=90, relatorio_mensal=False):
    """Executa todas as rotinas e retorna um resumo. Testável sem CLI."""
    log = configurar_log()
    hoje = date.today()
    log.info("=== Motor de automações — início (%s) ===", hoje.isoformat())
    criar_tabelas()
    db = SessionLocal()
    resumo = {"data": hoje.isoformat(), "alertas_garantia": 0, "equipamentos_parados": 0, "relatorio_mensal": None}
    try:
        alertas = buscar_alertas(db, dias=30, hoje=hoje)
        salvar_alertas(alertas, RELATORIOS_DIR / f"alertas_garantia_{hoje.isoformat()}.csv")
        resumo["alertas_garantia"] = len(alertas)
        log.info("[1/3] Alertas de garantia: %d (vencidas: %d, vencendo em 7d: %d)",
                 len(alertas),
                 sum(1 for a in alertas if a["categoria"] == "vencida"),
                 sum(1 for a in alertas if a["categoria"] == "vence_7d"))

        problemas = buscar_problemas(db, dias_parado=dias_parado, hoje=hoje)
        salvar_parados(problemas, RELATORIOS_DIR / f"equipamentos_parados_{hoje.isoformat()}.csv")
        resumo["equipamentos_parados"] = len(problemas)
        log.info("[2/3] Equipamentos parados/sem responsável: %d", len(problemas))

        if relatorio_mensal or hoje.day == 1:
            mes = hoje.strftime("%Y-%m")
            resumo_mes = gerar_resumo(db, mes)
            salvar_relatorio(resumo_mes, RELATORIOS_DIR / f"relatorio_{mes}.csv")
            resumo["relatorio_mensal"] = resumo_mes
            log.info("[3/3] Relatório mensal %s gerado: %d entradas, %d baixas, R$ %.2f em manutenções",
                     mes, resumo_mes["entradas"], resumo_mes["baixas"], resumo_mes["custo_manutencoes"])
        else:
            log.info("[3/3] Relatório mensal pulado (só no dia 1º — use --relatorio-mensal para forçar)")
    finally:
        db.close()
    log.info("=== Motor de automações — fim: %s ===", resumo)
    return resumo


def main():
    parser = argparse.ArgumentParser(description="Roda todas as automações diárias do Inventário de TI.")
    parser.add_argument("--dias-parado", type=int, default=90)
    parser.add_argument("--relatorio-mensal", action="store_true", help="Força a geração do relatório mensal")
    args = parser.parse_args()
    rodar(dias_parado=args.dias_parado, relatorio_mensal=args.relatorio_mensal)


if __name__ == "__main__":
    main()
