"""
AV04 - Schulz S.A.

Teste automatico do executavel Windows.

Objetivo:
Verificar se o arquivo Schulz_Calibracao.exe
consegue gerar PDFs de equipamentos aprovados
e reprovados.

Os dados utilizados sao ficticios.
"""

import os
import sqlite3
import subprocess
import tempfile
from pathlib import Path


# Pasta principal do projeto.
PROJETO = Path(__file__).resolve().parent.parent

# Executavel gerado pelo GitHub Actions.
EXECUTAVEL = PROJETO / "dist" / "Schulz_Calibracao.exe"

# Estrutura das tabelas SQLite.
SCRIPT_SQL = PROJETO / "03_banco.sql"


def preparar_dados(pasta):
    """Cria um banco temporario com dois equipamentos."""

    pasta_dados = pasta / "Schulz_Calibracao"
    pasta_dados.mkdir(parents=True, exist_ok=True)

    caminho_banco = pasta_dados / "schulz_calibracao.db"

    with sqlite3.connect(str(caminho_banco)) as banco:

        # Cria as tabelas do projeto.
        banco.executescript(
            SCRIPT_SQL.read_text(encoding="utf-8")
        )

        # Cadastra um tecnico ficticio.
        banco.execute(
            "INSERT INTO tecnicos (nome, tipo) VALUES (?, ?)",
            ("Tecnico de Teste", "TECNICO")
        )

        # Cadastra dois equipamentos ficticios.
        banco.execute(
            """INSERT INTO equipamentos
               (codigo, denominacao, fabricante)
               VALUES (?, ?, ?)""",
            ("TESTE-APROVADO", "Termometro A", "Teste")
        )

        banco.execute(
            """INSERT INTO equipamentos
               (codigo, denominacao, fabricante)
               VALUES (?, ?, ?)""",
            ("TESTE-REPROVADO", "Termometro B", "Teste")
        )

        # Medicao dentro da tolerancia.
        banco.execute(
            """INSERT INTO medicoes
               (id_equipamento, id_tecnico, data_medicao,
                parametro, valor_nominal, tolerancia_positiva,
                tolerancia_negativa, valor_obtido, erro, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                1, 1, "2026-11-28", "Temperatura",
                100, 5, 5, 103, 3, "CONFORME"
            )
        )

        # Medicao fora da tolerancia.
        banco.execute(
            """INSERT INTO medicoes
               (id_equipamento, id_tecnico, data_medicao,
                parametro, valor_nominal, tolerancia_positiva,
                tolerancia_negativa, valor_obtido, erro, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                2, 1, "2026-11-28", "Temperatura",
                100, 5, 5, 108, 8, "NAO CONFORME"
            )
        )

        banco.commit()


def testar_executavel():
    """Executa o programa Windows e verifica os PDFs."""

    if not EXECUTAVEL.is_file():
        raise FileNotFoundError(
            "Executavel nao encontrado: {}".format(EXECUTAVEL)
        )

    # A pasta temporaria evita alterar dados reais.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as diretorio:

        pasta = Path(diretorio)
        preparar_dados(pasta)

        # O programa Windows gravara os dados nesta pasta.
        ambiente = os.environ.copy()
        ambiente["LOCALAPPDATA"] = str(pasta)

        equipamentos = [
            "TESTE-APROVADO",
            "TESTE-REPROVADO"
        ]

        for codigo in equipamentos:

            print("Testando:", codigo)

            # Executa o .exe gerado pelo PyInstaller.
            resultado = subprocess.run(
                [str(EXECUTAVEL), "--emitir", codigo],
                env=ambiente,
                timeout=90,
                capture_output=True,
                text=True
            )

            if resultado.returncode != 0:
                raise RuntimeError(
                    "Falha ao executar {}. Codigo: {}".format(
                        codigo, resultado.returncode
                    )
                )

            # Confere se o PDF foi realmente criado.
            pdf = (
                pasta
                / "Schulz_Calibracao"
                / "resultados"
                / ("Relatorio_" + codigo + ".pdf")
            )

            if not pdf.is_file():
                raise AssertionError(
                    "PDF nao foi gerado: {}".format(pdf)
                )

            # Confere se o arquivo tem a assinatura de PDF.
            with pdf.open("rb") as arquivo:
                assinatura = arquivo.read(5)

            if assinatura != b"%PDF-":
                raise AssertionError(
                    "Arquivo gerado nao e um PDF valido."
                )

            print("PDF gerado com sucesso:", pdf.name)

    print("TESTE WINDOWS CONCLUIDO COM SUCESSO!")


if __name__ == "__main__":
    testar_executavel()
