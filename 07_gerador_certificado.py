"""AV04 Schulz S.A. - MVP academico de importacao e relatorio de calibracao.

Requer Python 3.8+, openpyxl e reportlab. Nao emite certificado oficial.
"""
import argparse
import datetime as dt
import math
import os
import sqlite3
import sys
from pathlib import Path

from openpyxl import load_workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


BASE = Path(__file__).resolve().parent
if getattr(sys, "frozen", False):
    # No Windows instalado, gravar dados no perfil do usuario (nao dentro do exe).
    BASE_DADOS = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Schulz_Calibracao"
    RECURSOS = Path(getattr(sys, "_MEIPASS", str(BASE)))
else:
    BASE_DADOS = BASE
    RECURSOS = BASE
BASE_DADOS.mkdir(parents=True, exist_ok=True)
BANCO = BASE_DADOS / "schulz_calibracao.db"
SQL = RECURSOS / "03_banco.sql"
SAIDA = BASE_DADOS / "resultados"
INVALIDOS = {"", "???", "----", "#REF!", "#VALUE!", "#NAME?", "#DIV/0!", "00/00/0000"}


def limpar_texto(valor):
    """Remove espacos excedentes, mantendo acentos e identificadores."""
    if valor is None:
        return ""
    texto = " ".join(str(valor).strip().split())
    return "" if texto.upper() in INVALIDOS else texto


def numero(valor, campo, linha):
    """Rejeita dados invalidos em vez de transforma-los em zero."""
    if isinstance(valor, bool) or valor is None or str(valor).strip().upper() in INVALIDOS:
        raise ValueError("Linha {}: {} ausente/invalido".format(linha, campo))
    try:
        resultado = float(str(valor).replace(",", "."))
    except (ValueError, TypeError):
        raise ValueError("Linha {}: {} nao e numerico".format(linha, campo))
    if not math.isfinite(resultado):
        raise ValueError("Linha {}: {} nao e finito".format(linha, campo))
    return resultado


def conectar():
    conexao = sqlite3.connect(str(BANCO))
    conexao.execute("PRAGMA foreign_keys=ON")
    return conexao


def preparar_banco():
    """Cria tabelas da AV02 sem substituir um banco existente."""
    with conectar() as db:
        tabelas = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='medicoes'").fetchone()
        if not tabelas:
            db.executescript(SQL.read_text(encoding="utf-8"))
        db.execute("""CREATE TABLE IF NOT EXISTS importacoes_av04 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            arquivo TEXT NOT NULL, data_importacao TEXT NOT NULL,
            codigo_equipamento TEXT NOT NULL, quantidade INTEGER NOT NULL,
            avisos TEXT NOT NULL)""")


def ler_mmc(caminho):
    """Le estrutura Report da MMC; nao interpreta formula desconhecida."""
    livro = load_workbook(str(caminho), read_only=True, data_only=True)
    try:
        if "Report" not in livro.sheetnames:
            raise ValueError("Formato ainda nao suportado: esperado aba Report da MMC")
        aba = livro["Report"]
        linhas = list(aba.iter_rows(values_only=True))
        cabecalho = ("Characteristic", "Actual", "Nominal", "Upper Tol", "Lower Tol", "Deviation")
        inicio = next((i for i, linha in enumerate(linhas)
                       if tuple(linha[:6]) == cabecalho), None)
        if inicio is None:
            raise ValueError("Cabecalho de medicoes nao encontrado")
        meta = {}
        for i, linha in enumerate(linhas[:inicio]):
            for coluna, valor in enumerate(linha):
                chave = limpar_texto(valor)
                if chave in ("Measurement Plan", "Metrologista", "Date") and i + 1 < inicio:
                    proxima = linhas[i + 1]
                    if coluna < len(proxima):
                        meta[chave] = proxima[coluna]
        codigo = limpar_texto(meta.get("Measurement Plan"))
        tecnico = limpar_texto(meta.get("Metrologista"))
        data = meta.get("Date")
        if not codigo or not tecnico:
            raise ValueError("Plano de medicao ou metrologista nao identificado")
        if isinstance(data, (dt.date, dt.datetime)):
            data = data.date().isoformat() if isinstance(data, dt.datetime) else data.isoformat()
        else:
            raise ValueError("Data do relatorio invalida")
        registros, avisos = [], []
        for indice, linha in enumerate(linhas[inicio + 1:], start=inicio + 2):
            if not any(v is not None for v in linha[:6]):
                continue
            parametro = limpar_texto(linha[0])
            if not parametro:
                continue
            try:
                obtido = numero(linha[1], "Actual", indice)
                nominal = numero(linha[2], "Nominal", indice)
                superior = numero(linha[3], "Upper Tol", indice)
                inferior = numero(linha[4], "Lower Tol", indice)
                if superior < 0 or inferior > 0:
                    raise ValueError("Linha {}: limites de tolerancia inconsistentes".format(indice))
                # Upper/Lower Tol sao desvios em relacao ao nominal.
                conforme = nominal + inferior <= obtido <= nominal + superior
                desvio = obtido - nominal
                if linha[5] is not None:
                    try:
                        desvio_origem = numero(linha[5], "Deviation", indice)
                        if abs(desvio_origem - desvio) > 0.000001:
                            avisos.append("Linha {}: Deviation difere de Actual - Nominal".format(indice))
                    except ValueError as erro:
                        avisos.append(str(erro))
                registros.append((parametro, nominal, superior, abs(inferior), obtido,
                                  desvio, "CONFORME" if conforme else "NAO CONFORME"))
            except ValueError as erro:
                avisos.append(str(erro))
        if not registros:
            raise ValueError("Nenhuma medicao valida encontrada")
        return codigo, tecnico, data, registros, avisos
    finally:
        livro.close()


def importar(caminho):
    """Importa atomicamente: se falhar, nenhuma medicao e gravada."""
    caminho = Path(caminho)
    codigo, tecnico, data, registros, avisos = ler_mmc(caminho)
    preparar_banco()
    with conectar() as db:
        # Evita duplicar o mesmo relatorio caso seja importado novamente.
        if db.execute("SELECT 1 FROM importacoes_av04 WHERE arquivo=? AND codigo_equipamento=?",
                      (caminho.name, codigo)).fetchone():
            raise ValueError("Este arquivo ja foi importado para o equipamento informado")
        cursor = db.execute("INSERT INTO tecnicos(nome,tipo) VALUES (?, 'TECNICO')", (tecnico,))
        id_tecnico = cursor.lastrowid
        existente = db.execute("SELECT id_equipamento FROM equipamentos WHERE codigo=?", (codigo,)).fetchone()
        if existente:
            id_equipamento = existente[0]
        else:
            id_equipamento = db.execute(
                "INSERT INTO equipamentos(codigo,denominacao,fabricante) VALUES (?,?,?)",
                (codigo, "Plano de medicao MMC", "Nao informado")
            ).lastrowid
        for parametro, nominal, superior, inferior, obtido, erro, status in registros:
            db.execute("""INSERT INTO medicoes
                (id_equipamento,id_tecnico,data_medicao,parametro,valor_nominal,
                 tolerancia_positiva,tolerancia_negativa,valor_obtido,erro,status)
                VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (id_equipamento,id_tecnico,data,parametro,nominal,superior,inferior,obtido,erro,status))
        db.execute("INSERT INTO importacoes_av04(arquivo,data_importacao,codigo_equipamento,quantidade,avisos) VALUES (?,?,?,?,?)",
                   (caminho.name, dt.datetime.now().isoformat(timespec="seconds"),codigo,len(registros),"\n".join(avisos)))
    return codigo, len(registros), avisos


def equipamentos():
    preparar_banco()
    with conectar() as db:
        return db.execute("SELECT codigo FROM equipamentos ORDER BY codigo").fetchall()


def emitir(codigo):
    """Gera PDF demonstrativo com dados consultados por JOIN no SQLite."""
    preparar_banco()
    with conectar() as db:
        linhas = db.execute("""SELECT e.codigo,e.denominacao,t.nome,m.data_medicao,
            m.parametro,m.valor_nominal,m.valor_obtido,m.tolerancia_positiva,
            m.tolerancia_negativa,m.erro,m.status FROM medicoes m
            JOIN equipamentos e ON e.id_equipamento=m.id_equipamento
            JOIN tecnicos t ON t.id_tecnico=m.id_tecnico
            WHERE e.codigo=? ORDER BY m.id_medicao""", (codigo,)).fetchall()
    if not linhas:
        raise ValueError("Nao ha medicoes para este equipamento")
    SAIDA.mkdir(exist_ok=True)
    nome_seguro = "".join(c if c.isalnum() or c in "-_" else "_" for c in codigo)[:70]
    destino = SAIDA / ("Relatorio_" + nome_seguro + ".pdf")
    estilos = getSampleStyleSheet()
    fonte = "DejaVu"
    caminho_fonte = RECURSOS / "DejaVuSans.ttf"
    if caminho_fonte.exists():
        pdfmetrics.registerFont(TTFont(fonte, str(caminho_fonte)))
    else:
        fonte = "Helvetica"  # Fallback usado no Windows empacotado.
    for estilo in ("Title", "Normal", "Heading2", "BodyText"):
        estilos[estilo].fontName = fonte
    doc = SimpleDocTemplate(str(destino),pagesize=A4,rightMargin=36,leftMargin=36)
    geral = "REPROVADO" if any(l[10] == "NAO CONFORME" for l in linhas) else "APROVADO"
    elementos = [Paragraph("Schulz S.A. - Resultado de Calibracao (MVP academico)", estilos["Title"]),
                 Paragraph("Documento demonstrativo - nao substitui certificado oficial", estilos["Normal"]),
                 Spacer(1,14),
                 Paragraph("Plano/equipamento: {}".format(codigo),estilos["Normal"]),
                 Paragraph("Tecnico registrado: {}".format(linhas[0][2]),estilos["Normal"]),
                 Paragraph("Data da medicao: {}".format(linhas[0][3]),estilos["Normal"]),
                 Paragraph("Resultado geral: {}".format(geral),estilos["Heading2"]),
                 Spacer(1,10)]
    dados = [["Parametro","Nominal","Obtido","Tol. +","Tol. -","Status"]]
    for l in linhas:
        dados.append([Paragraph(str(l[4]),estilos["BodyText"]),
                      "{:g}".format(l[5]),"{:g}".format(l[6]),"{:g}".format(l[7]),
                      "{:g}".format(l[8]),l[10]])
    tabela=Table(dados,repeatRows=1,colWidths=[165,65,65,65,65,95],hAlign="LEFT")
    tabela.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.lightgrey),
                               ("FONTNAME",(0,0),(-1,-1),fonte),
                               ("GRID",(0,0),(-1,-1),0.25,colors.grey),
                               ("VALIGN",(0,0),(-1,-1),"TOP"),
                               ("FONTSIZE",(0,0),(-1,-1),8),
                               ("BOTTOMPADDING",(0,0),(-1,-1),6)]))
    elementos.extend([tabela,Spacer(1,15),Paragraph(
        "Criterio demonstrativo: nominal - tolerancia negativa <= obtido <= nominal + tolerancia positiva. "
        "Confirmar criterio, incerteza, procedimento, padrao e assinatura com a Schulz antes de uso oficial.",
        estilos["Normal"])])
    doc.build(elementos)
    return destino, geral


def interface():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    janela=tk.Tk()
    janela.title("Schulz - Calibracao | MVP AV04")
    janela.geometry("650x380")
    ttk.Label(janela,text="Sistema de Calibracao - MVP Academico",font=("Arial",16)).pack(pady=15)
    ttk.Label(janela,text="Importe um relatorio MMC e gere o resultado demonstrativo.").pack()
    campo=ttk.Combobox(janela,width=55,state="readonly")
    campo.pack(pady=16)

    def atualizar():
        campo["values"]=[x[0] for x in equipamentos()]
        if campo["values"]: campo.current(0)

    def importar_click():
        arquivo=filedialog.askopenfilename(filetypes=[("Excel","*.xlsx")])
        if not arquivo:return
        try:
            codigo,quantidade,avisos=importar(arquivo)
            atualizar()
            campo.set(codigo)
            messagebox.showinfo("Importacao", "{} medicoes importadas.\n{} avisos.\nVerifique o log na documentacao.".format(quantidade,len(avisos)))
        except Exception as erro:
            messagebox.showerror("Falha na importacao",str(erro))

    def emitir_click():
        try:
            arquivo,status=emitir(campo.get())
            messagebox.showinfo("Resultado", "{}\nPDF salvo em:\n{}".format(status,arquivo))
        except Exception as erro:
            messagebox.showerror("Falha na emissao",str(erro))

    ttk.Button(janela,text="Importar planilha MMC",command=importar_click).pack(pady=8)
    ttk.Button(janela,text="Gerar relatorio PDF",command=emitir_click).pack(pady=8)
    ttk.Label(janela,text="Nao usar como certificado metrologico oficial.",foreground="red").pack(pady=18)
    atualizar()
    janela.mainloop()


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description="Schulz - MVP AV04")
    parser.add_argument("--importar",metavar="PLANILHA")
    parser.add_argument("--emitir",metavar="CODIGO")
    args=parser.parse_args()
    if args.importar:
        codigo,total,avisos=importar(args.importar)
        print("Importadas {} medicoes do equipamento {}; {} avisos".format(total,codigo,len(avisos)))
        for aviso in avisos: print("AVISO:",aviso)
    elif args.emitir:
        print(emitir(args.emitir))
    else:
        interface()
