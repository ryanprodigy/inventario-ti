"""Importa equipamentos de CSV ou XLSX para o banco.

Valida cada linha e continua mesmo com erros — no fim mostra um relatório
com quantos foram importados, quantos já existiam e quais linhas falharam.

Uso:
    python scripts/importar_planilha.py --arquivo data/exemplo_equipamentos.csv
    python scripts/importar_planilha.py --arquivo planilha.xlsx --db sqlite:///./inventario.db

Colunas esperadas (cabeçalho): tipo, marca, modelo, numero_patrimonio, serial,
usuario_email, setor, status, data_compra, garantia_ate, valor_compra, observacoes
Datas no formato AAAA-MM-DD. valor_compra aceita 4899.90 ou 4.899,90.
"""
import argparse
import csv
import sys
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal, criar_tabelas  # noqa: E402
from app.models import TIPOS_EQUIPAMENTO, STATUS_EQUIPAMENTO, Equipamento, Setor, Usuario  # noqa: E402

COLUNAS_OBRIGATORIAS = {"tipo", "marca", "modelo", "numero_patrimonio"}


def parse_data(valor):
    """AAAAMMDD / AAAA-MM-DD -> date. Vazio -> None."""
    if not valor or str(valor).strip() in ("", "nan", "None"):
        return None
    texto = str(valor).strip()
    try:
        ano, mes, dia = (int(p) for p in texto.split("-"))
        return date(ano, mes, dia)
    except ValueError:
        raise ValueError(f"data inválida: {valor!r} (use AAAA-MM-DD)")


def parse_valor(valor):
    """'4.899,90' ou '4899.90' -> Decimal. Vazio -> 0."""
    if valor is None or str(valor).strip() in ("", "nan"):
        return Decimal("0")
    texto = str(valor).strip().replace("R$", "").strip()
    if "," in texto:  # formato brasileiro: 4.899,90
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return Decimal(texto)
    except InvalidOperation:
        raise ValueError(f"valor inválido: {valor!r}")


def validar_linha(linha: dict, numero_linha: int) -> list[str]:
    """Retorna a lista de erros da linha (vazia = válida). Função pura, testável."""
    erros = []
    for coluna in COLUNAS_OBRIGATORIAS:
        if not str(linha.get(coluna) or "").strip():
            erros.append(f"campo obrigatório vazio: {coluna}")
    tipo = str(linha.get("tipo") or "").strip().lower()
    if tipo and tipo not in TIPOS_EQUIPAMENTO:
        erros.append(f"tipo inválido: {tipo!r} (use: {', '.join(TIPOS_EQUIPAMENTO)})")
    status = str(linha.get("status") or "estoque").strip().lower()
    if status not in STATUS_EQUIPAMENTO:
        erros.append(f"status inválido: {status!r}")
    for campo in ("data_compra", "garantia_ate"):
        try:
            parse_data(linha.get(campo))
        except ValueError as e:
            erros.append(str(e))
    try:
        if parse_valor(linha.get("valor_compra")) < 0:
            erros.append("valor_compra não pode ser negativo")
    except ValueError as e:
        erros.append(str(e))
    return erros


def ler_arquivo(caminho: Path) -> list[dict]:
    """Lê CSV (biblioteca padrão) ou XLSX (pandas, se instalado)."""
    if caminho.suffix.lower() == ".csv":
        with caminho.open(newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))
    if caminho.suffix.lower() in (".xlsx", ".xls"):
        try:
            import pandas as pd
        except ImportError:
            raise SystemExit("Para importar .xlsx, instale: pip install pandas openpyxl")
        df = pd.read_excel(caminho, dtype=str).fillna("")
        return df.to_dict("records")
    raise SystemExit(f"Formato não suportado: {caminho.suffix} (use .csv ou .xlsx)")


def importar(caminho: Path, db=None):
    """Importa o arquivo. Retorna dict com importados, ignorados e erros."""
    linhas = ler_arquivo(caminho)
    if linhas and not COLUNAS_OBRIGATORIAS.issubset({(k or "").strip() for k in linhas[0]}):
        faltando = COLUNAS_OBRIGATORIAS - {(k or "").strip() for k in linhas[0]}
        raise SystemExit(f"Cabeçalho incompleto. Faltando: {', '.join(sorted(faltando))}")

    fechar = False
    if db is None:
        criar_tabelas()
        db = SessionLocal()
        fechar = True
    try:
        setores = {s.nome: s for s in db.query(Setor).all()}
        usuarios = {u.email: u for u in db.query(Usuario).all()}
        resultado = {"importados": 0, "ignorados": 0, "erros": []}

        for i, linha in enumerate(linhas, start=2):  # linha 1 = cabeçalho
            linha = {(k or "").strip(): (v.strip() if isinstance(v, str) else v) for k, v in linha.items()}
            erros = validar_linha(linha, i)
            if erros:
                resultado["erros"].append((i, linha.get("numero_patrimonio") or "(sem patrimônio)", erros))
                continue
            if db.query(Equipamento).filter_by(numero_patrimonio=linha["numero_patrimonio"]).first():
                resultado["ignorados"] += 1
                continue

            setor_nome = linha.get("setor") or None
            setor = setores.get(setor_nome) if setor_nome else None
            if setor_nome and not setor:
                setor = Setor(nome=setor_nome)
                db.add(setor)
                db.flush()
                setores[setor_nome] = setor
            usuario = usuarios.get(linha.get("usuario_email") or "") if linha.get("usuario_email") else None

            db.add(Equipamento(
                tipo=linha["tipo"].lower(),
                marca=linha["marca"],
                modelo=linha["modelo"],
                numero_patrimonio=linha["numero_patrimonio"],
                serial=linha.get("serial") or None,
                usuario_id=usuario.id if usuario else None,
                setor_id=setor.id if setor else None,
                status=(linha.get("status") or "estoque").lower(),
                data_compra=parse_data(linha.get("data_compra")),
                garantia_ate=parse_data(linha.get("garantia_ate")),
                valor_compra=parse_valor(linha.get("valor_compra")),
                observacoes=linha.get("observacoes") or None,
            ))
            resultado["importados"] += 1
        db.commit()
        return resultado
    finally:
        if fechar:
            db.close()


def main():
    parser = argparse.ArgumentParser(description="Importa equipamentos de CSV/XLSX para o banco.")
    parser.add_argument("--arquivo", required=True, help="Caminho do .csv ou .xlsx")
    args = parser.parse_args()

    caminho = Path(args.arquivo)
    if not caminho.exists():
        raise SystemExit(f"Arquivo não encontrado: {caminho}")

    resultado = importar(caminho)
    print(f"Importados: {resultado['importados']} | Já existiam (ignorados): {resultado['ignorados']} | Com erro: {len(resultado['erros'])}")
    for linha, patrimonio, erros in resultado["erros"]:
        print(f"  linha {linha} ({patrimonio}): {'; '.join(erros)}")


if __name__ == "__main__":
    main()
