"""Converte o manual Markdown para PDF legivel (sem bibliotecas de Markdown extras)."""
from html import escape
from pathlib import Path
from reportlab.lib import colors
from reportlab.graphics.shapes import Drawing, Rect, String, Line
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether, Image
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

base = Path(__file__).resolve().parent
origem = (base / "08_mvp_final_manual.md").read_text(encoding="utf-8")
destino = base / "08_mvp_final_manual.pdf"
estilos = getSampleStyleSheet()
pdfmetrics.registerFont(TTFont("DejaVu", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DejaVuMono", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"))
for chave in ("Title", "Heading1", "BodyText"):
    estilos[chave].fontName = "DejaVu"
estilos["Code"].fontName = "DejaVuMono"
estilos.add(ParagraphStyle(name="CabecalhoAV", parent=estilos["Heading1"], spaceBefore=16, spaceAfter=8))
estilos.add(ParagraphStyle(name="CorpoAV", parent=estilos["BodyText"], leading=14, spaceAfter=7))
estilos.add(ParagraphStyle(name="CodigoAV", parent=estilos["Code"], fontSize=8, leading=10, spaceAfter=3))

def desenhar_fluxo():
    """Desenha a arquitetura do MVP no PDF."""
    desenho = Drawing(480, 390)

    etapas = [
        "1. Planilha Excel MMC",
        "2. ETL e higienizacao",
        "3. Validacao dos dados",
        "4. Banco de dados SQLite",
        "5. Consulta JOIN e classificacao",
        "6. Relatorio PDF"
    ]

    for indice, titulo in enumerate(etapas):
        y = 335 - indice * 62

        caixa = Rect(
            75, y, 330, 42,
            rx=8, ry=8,
            fillColor=colors.HexColor("#E8F1FA"),
            strokeColor=colors.HexColor("#2563A6")
        )
        desenho.add(caixa)

        desenho.add(String(
            240, y + 16, titulo,
            textAnchor="middle",
            fontName="DejaVu",
            fontSize=11
        ))

        if indice < len(etapas) - 1:
            desenho.add(Line(
                240, y, 240, y - 20,
                strokeColor=colors.HexColor("#2563A6"),
                strokeWidth=2
            ))

            desenho.add(Line(
                235, y - 15, 240, y - 20,
                strokeColor=colors.HexColor("#2563A6")
            ))

            desenho.add(Line(
                245, y - 15, 240, y - 20,
                strokeColor=colors.HexColor("#2563A6")
            ))

    return desenho

elementos = []
em_codigo = False
for texto in origem.splitlines():
    linha = texto.strip()

    if linha.startswith("```mermaid"):
        elementos.append(desenhar_fluxo())
        em_codigo = True
        continue

    if linha.startswith("```"):
        em_codigo = not em_codigo
        continue

    if em_codigo:
        continue

	    # Identifica imagens inseridas no Markdown.
    if linha.startswith("![") and "](" in linha and linha.endswith(")"):

        # Recupera o caminho da imagem.
        caminho_relativo = linha.split("](", 1)[1][:-1]
        caminho_imagem = base / caminho_relativo

        # Verifica se a imagem existe.
        if not caminho_imagem.is_file():
            raise FileNotFoundError(
                "Imagem nao encontrada: {}".format(caminho_imagem)
            )

        # Carrega a imagem.
        figura = Image(str(caminho_imagem))

        # Ajusta o tamanho para caber na pagina A4.
        largura_maxima = 500
        altura_maxima = 300

        escala = min(
            largura_maxima / figura.imageWidth,
            altura_maxima / figura.imageHeight,
            1
        )

        figura.drawWidth = figura.imageWidth * escala
        figura.drawHeight = figura.imageHeight * escala

        # Adiciona a imagem ao PDF.
        elementos.append(figura)
        elementos.append(Spacer(1, 12))

        continue
    if linha.startswith("# "):
        estilo = estilos["Title"]
        linha = linha[2:]
    elif linha.startswith("## "):
        estilo = estilos["CabecalhoAV"]
        linha = linha[3:]
    elif em_codigo:
        estilo = estilos["CodigoAV"]
    else:
        estilo = estilos["CorpoAV"]
        if linha.startswith("- "):
            linha = "• " + linha[2:]
        if linha.startswith("| "):
            # Tabelas Markdown: cada linha e mostrada como registro de texto.
            if all(c in "|:- " for c in linha):
                continue
            linha = linha.replace("|", "   /   ").strip(" / ")
    linha = escape(linha).replace("**", "")
    elementos.append(Paragraph(linha, estilo))

def rodape(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawRightString(A4[0] - 40, 28, "AV04 Schulz - Pagina {}".format(doc.page))
    canvas.restoreState()

doc = SimpleDocTemplate(str(destino), pagesize=A4, leftMargin=42, rightMargin=42,
                        topMargin=42, bottomMargin=48)
doc.build(elementos, onFirstPage=rodape, onLaterPages=rodape)
print(destino)
