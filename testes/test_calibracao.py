"""Testes independentes de planilhas e de interface grafica."""
import importlib.util
import unittest
from pathlib import Path

MODULO = Path(__file__).resolve().parents[1] / "07_gerador_certificado.py"
spec = importlib.util.spec_from_file_location("schulz", str(MODULO))
schulz = importlib.util.module_from_spec(spec)
spec.loader.exec_module(schulz)


class Testes(unittest.TestCase):
    def test_limpeza(self):
        self.assertEqual(schulz.limpar_texto("  equipamento   teste  "), "equipamento teste")
        self.assertEqual(schulz.limpar_texto("???"), "")

    def test_valor_zero_e_valido(self):
        self.assertEqual(schulz.numero(0, "Nominal", 1), 0)

    def test_ausencia_nao_vira_zero(self):
        for valor in (None, "#REF!", "----", "???"):
            with self.subTest(valor=valor):
                with self.assertRaises(ValueError):
                    schulz.numero(valor, "Actual", 5)

    def test_nao_aceitar_infinito(self):
        with self.assertRaises(ValueError):
            schulz.numero(float("inf"), "Actual", 5)


if __name__ == "__main__":
    unittest.main()
