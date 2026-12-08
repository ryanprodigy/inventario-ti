"""Seed via ORM — dados fictícios com datas relativas a hoje.

Por que datas relativas? Assim os alertas de garantia (7/15/30 dias)
sempre têm exemplos ao rodar a demo, em qualquer data.
Rode: python seed.py [--limpar]

Usa a mesma DATABASE_URL do app/database.py (SQLite por padrão).
"""
import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.database import SessionLocal, criar_tabelas  # noqa: E402
from app.models import Equipamento, Manutencao, Movimentacao, Setor, Usuario  # noqa: E402

HOJE = date.today()


def d(dias: int) -> date:
    """Data relativa a hoje (dias negativos = passado)."""
    return HOJE + timedelta(days=dias)


SETORES = [
    ("TI", "Tecnologia da Informação", "Ana Souza"),
    ("Financeiro", "Financeiro e Contabilidade", "Mariana Lima"),
    ("RH", "Recursos Humanos", "Fernanda Costa"),
    ("Comercial", "Vendas e Comercial", "Pedro Almeida"),
    ("Operações", "Produção e Operações", "João Pereira"),
]

USUARIOS = [
    ("Ana Souza", "ana.souza@empresa.com.br", "Analista de Suporte N1", "TI"),
    ("Carlos Mendes", "carlos.mendes@empresa.com.br", "Técnico de TI", "TI"),
    ("Mariana Lima", "mariana.lima@empresa.com.br", "Analista Financeiro", "Financeiro"),
    ("João Pereira", "joao.pereira@empresa.com.br", "Supervisor de Operações", "Operações"),
    ("Fernanda Costa", "fernanda.costa@empresa.com.br", "Analista de RH", "RH"),
    ("Pedro Almeida", "pedro.almeida@empresa.com.br", "Vendedor", "Comercial"),
]

# (tipo, marca, modelo, patrimonio, serial, email_responsavel, setor, status,
#  dias_compra, dias_garantia, valor, obs)
EQUIPAMENTOS = [
    ("notebook", "Dell", "Latitude 3440", "TI-0001", "DL3440BR001", "ana.souza@empresa.com.br", "TI", "em_uso", -640, 90, 4899.90, "Notebook da analista de suporte"),
    ("notebook", "Lenovo", "ThinkPad E14", "TI-0002", "LNVE14BR002", "carlos.mendes@empresa.com.br", "TI", "em_uso", -570, 160, 5299.00, None),
    ("monitor", "Samsung", 'Smart Monitor M5 27"', "TI-0003", "SMM527BR003", None, "TI", "estoque", -540, 13, 1299.00, "Reserva — garantia vencendo em 13 dias"),
    ("monitor", "LG", 'UltraWide 29"', "TI-0004", "LGUW29BR004", "mariana.lima@empresa.com.br", "Financeiro", "em_uso", -760, 21, 1599.90, None),
    ("pc", "HP", "ProDesk 400 G7", "TI-0005", "HPPD400BR005", "joao.pereira@empresa.com.br", "Operações", "em_uso", -860, -5, 3499.00, "Garantia vencida — avaliar renovação"),
    ("impressora", "HP", "LaserJet Pro M404", "TI-0006", "HPLJ404BR006", None, "TI", "em_uso", -1030, 24, 1899.00, "Impressora do setor de TI"),
    ("celular", "Samsung", "Galaxy A54", "TI-0007", "SMGA54BR007", "pedro.almeida@empresa.com.br", "Comercial", "em_uso", -690, 45, 1799.00, "Celular corporativo"),
    ("notebook", "Dell", "Vostro 3520", "TI-0008", "DLV3520BR008", None, "TI", "manutencao", -820, 3, 3999.00, "Em manutenção — troca de SSD"),
    ("monitor", "Dell", 'P2422H 24"', "TI-0009", "DLP2422BR009", "ana.souza@empresa.com.br", "TI", "em_uso", -610, 120, 1099.00, None),
    ("servidor", "Dell", "PowerEdge T150", "TI-0010", "DLPET150BR010", None, "TI", "em_uso", -950, 540, 12999.00, "Servidor de arquivos"),
    ("tablet", "Samsung", "Galaxy Tab A8", "TI-0011", "SMGTA8BR011", None, "RH", "estoque", -500, 220, 1199.00, "Reserva para treinamentos"),
    ("impressora", "Epson", "EcoTank L3250", "TI-0012", "EPETL3250BR012", None, "Financeiro", "em_uso", -700, 60, 1399.00, None),
    ("pc", "Lenovo", "ThinkCentre M70s", "TI-0013", "LNVM70SBR013", "fernanda.costa@empresa.com.br", "RH", "em_uso", -470, 260, 4199.00, None),
    ("notebook", "Apple", "MacBook Air M2", "TI-0014", "APMBA2BR014", None, "TI", "em_uso", -430, 300, 9499.00, "Design — licença Adobe"),
    ("periferico", "Logitech", "MX Master 3S", "TI-0015", "LGMM3SBR015", None, "TI", "estoque", -390, 340, 499.00, None),
]


def main():
    parser = argparse.ArgumentParser(description="Popula o banco com dados fictícios.")
    parser.add_argument("--limpar", action="store_true", help="Apaga os dados antes de inserir")
    args = parser.parse_args()

    criar_tabelas()
    db = SessionLocal()
    try:
        if args.limpar:
            for modelo in (Manutencao, Movimentacao, Equipamento, Usuario, Setor):
                db.query(modelo).delete()
            db.commit()

        setores = {}
        for nome, descricao, responsavel in SETORES:
            s = db.query(Setor).filter_by(nome=nome).first() or Setor(nome=nome, descricao=descricao, responsavel=responsavel)
            db.add(s)
            db.flush()
            setores[nome] = s

        usuarios = {}
        for nome, email, cargo, setor_nome in USUARIOS:
            u = db.query(Usuario).filter_by(email=email).first() or Usuario(
                nome=nome, email=email, cargo=cargo, setor_id=setores[setor_nome].id
            )
            db.add(u)
            db.flush()
            usuarios[email] = u

        criados = 0
        for tipo, marca, modelo, patr, serial, email, setor_nome, status, dias_compra, dias_garantia, valor, obs in EQUIPAMENTOS:
            if db.query(Equipamento).filter_by(numero_patrimonio=patr).first():
                continue
            db.add(Equipamento(
                tipo=tipo, marca=marca, modelo=modelo, numero_patrimonio=patr, serial=serial,
                usuario_id=usuarios[email].id if email else None,
                setor_id=setores[setor_nome].id, status=status,
                data_compra=d(dias_compra), garantia_ate=d(dias_garantia),
                valor_compra=valor, observacoes=obs,
            ))
            criados += 1
        db.commit()

        # Histórico de exemplo (só na primeira carga)
        if not db.query(Movimentacao).first():
            e1 = db.query(Equipamento).filter_by(numero_patrimonio="TI-0001").first()
            e4 = db.query(Equipamento).filter_by(numero_patrimonio="TI-0004").first()
            e8 = db.query(Equipamento).filter_by(numero_patrimonio="TI-0008").first()
            db.add_all([
                Movimentacao(equipamento_id=e1.id, tipo="entrada", destino_setor_id=setores["TI"].id,
                             usuario_responsavel_id=usuarios["ana.souza@empresa.com.br"].id, motivo="Compra — novo colaborador"),
                Movimentacao(equipamento_id=e4.id, tipo="transferencia", origem_setor_id=setores["TI"].id,
                             destino_setor_id=setores["Financeiro"].id,
                             usuario_responsavel_id=usuarios["ana.souza@empresa.com.br"].id, motivo="Monitor realocado para o Financeiro"),
                Movimentacao(equipamento_id=e8.id, tipo="entrada", destino_setor_id=setores["TI"].id,
                             usuario_responsavel_id=usuarios["carlos.mendes@empresa.com.br"].id, motivo="Enviado para manutenção — troca de SSD"),
                Manutencao(equipamento_id=e8.id, tipo="corretiva", descricao="Troca de SSD 256GB por SSD 512GB",
                            custo=349.90, data_inicio=d(-2), status="em_andamento", tecnico_responsavel="Carlos Mendes"),
                Manutencao(equipamento_id=db.query(Equipamento).filter_by(numero_patrimonio="TI-0006").first().id,
                            tipo="preventiva", descricao="Limpeza interna e troca de toner", custo=189.00,
                            data_inicio=d(-17), data_fim=d(-17), status="concluida", tecnico_responsavel="Carlos Mendes"),
            ])
            db.commit()

        print(f"Seed concluído: {len(setores)} setores, {len(usuarios)} usuários, {criados} equipamentos novos.")
        print("Garantias vencendo em 30 dias (demo): TI-0003 (13d), TI-0004 (21d), TI-0006 (24d), TI-0008 (3d); vencida: TI-0005.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
