"""Testes da importação de planilha — sem banco, só validação e parsing."""
import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.importar_planilha import parse_data, parse_valor, validar_linha  # noqa: E402


def linha_valida(**overrides):
    linha = {
        "tipo": "notebook", "marca": "Dell", "modelo": "Latitude 3440",
        "numero_patrimonio": "TI-9999", "serial": "DL9999",
        "usuario_email": "", "setor": "TI", "status": "em_uso",
        "data_compra": "2024-03-10", "garantia_ate": "2027-03-10",
        "valor_compra": "4899.90", "observacoes": "",
    }
    linha.update(overrides)
    return linha


class TestValidarLinha(unittest.TestCase):
    def test_linha_valida_nao_tem_erros(self):
        self.assertEqual(validar_linha(linha_valida(), 2), [])

    def test_falta_patrimonio(self):
        erros = validar_linha(linha_valida(numero_patrimonio=""), 2)
        self.assertTrue(any("numero_patrimonio" in e for e in erros))

    def test_tipo_invalido(self):
        erros = validar_linha(linha_valida(tipo="geladeira"), 2)
        self.assertTrue(any("tipo inválido" in e for e in erros))

    def test_status_invalido(self):
        erros = validar_linha(linha_valida(status="perdido"), 2)
        self.assertTrue(any("status inválido" in e for e in erros))

    def test_data_invalida(self):
        erros = validar_linha(linha_valida(data_compra="10/03/2024"), 2)
        self.assertTrue(any("data inválida" in e for e in erros))

    def test_valor_negativo(self):
        erros = validar_linha(linha_valida(valor_compra="-10"), 2)
        self.assertTrue(any("negativo" in e for e in erros))


class TestParsing(unittest.TestCase):
    def test_parse_data(self):
        self.assertEqual(parse_data("2024-03-10"), date(2024, 3, 10))
        self.assertIsNone(parse_data(""))
        self.assertIsNone(parse_data(None))

    def test_parse_valor_brasileiro(self):
        self.assertEqual(parse_valor("4.899,90"), Decimal("4899.90"))
        self.assertEqual(parse_valor("4899.90"), Decimal("4899.90"))
        self.assertEqual(parse_valor(""), Decimal("0"))


if __name__ == "__main__":
    unittest.main()
