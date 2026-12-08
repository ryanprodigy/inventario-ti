"""Testes dos alertas de garantia — sem banco, só a classificação."""
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.alertas_garantia import classificar_garantia  # noqa: E402

HOJE = date(2026, 12, 7)


class TestClassificarGarantia(unittest.TestCase):
    def test_vencida(self):
        categoria, dias = classificar_garantia(HOJE - timedelta(days=5), HOJE)
        self.assertEqual((categoria, dias), ("vencida", -5))

    def test_vence_7d(self):
        self.assertEqual(classificar_garantia(HOJE + timedelta(days=3), HOJE)[0], "vence_7d")

    def test_vence_15d(self):
        self.assertEqual(classificar_garantia(HOJE + timedelta(days=13), HOJE)[0], "vence_15d")

    def test_vence_30d(self):
        self.assertEqual(classificar_garantia(HOJE + timedelta(days=24), HOJE)[0], "vence_30d")

    def test_ok(self):
        self.assertEqual(classificar_garantia(HOJE + timedelta(days=90), HOJE)[0], "ok")

    def test_sem_garantia(self):
        self.assertEqual(classificar_garantia(None, HOJE)[0], "sem_garantia")


if __name__ == "__main__":
    unittest.main()
