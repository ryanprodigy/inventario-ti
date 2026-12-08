"""Testes da verificação de parados — sem banco, com objetos simulados."""
import sys
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.verificar_parados import classificar_parado  # noqa: E402

HOJE = date(2026, 12, 7)


def equip(status, usuario_id=None, criado_ha_dias=10):
    return SimpleNamespace(
        status=status, usuario_id=usuario_id,
        criado_em=datetime(2026, 12, 7) - timedelta(days=criado_ha_dias),
    )


class TestClassificarParado(unittest.TestCase):
    def test_em_uso_sem_responsavel(self):
        self.assertEqual(classificar_parado(equip("em_uso", None), hoje=HOJE), "em_uso_sem_responsavel")

    def test_em_uso_com_responsavel_ok(self):
        self.assertIsNone(classificar_parado(equip("em_uso", usuario_id=1), hoje=HOJE))

    def test_parado_em_estoque_90_dias(self):
        self.assertEqual(classificar_parado(equip("estoque", criado_ha_dias=120), hoje=HOJE), "parado_em_estoque")

    def test_estoque_recente_ok(self):
        self.assertIsNone(classificar_parado(equip("estoque", criado_ha_dias=10), hoje=HOJE))

    def test_baixado_nunca_e_problema(self):
        self.assertIsNone(classificar_parado(equip("baixado", None, criado_ha_dias=500), hoje=HOJE))


if __name__ == "__main__":
    unittest.main()
