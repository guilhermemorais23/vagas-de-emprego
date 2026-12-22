"""Transforma o texto do currículo em PDF.

Formato do texto:
    # Nome
    Título profissional          (primeira linha depois do nome)
    Contato, links...            (demais linhas até a primeira seção)
    ## Seção
    ### Cargo | Empresa | Período
    Parágrafo com **negrito** e [link](https://...)
    - item de lista
"""
import re
import unicodedata
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate

TROCAS = str.maketrans({"→": "->", "←": "<-", "●": "•", "▪": "•", "‑": "-", "−": "-", "\t": " ", "\u202f": " "})
LINK = re.compile(r"\[([^\]]+)\]\(((?:https?://|mailto:)[^\s)]+)\)")
URL = re.compile(r'(?<!["\w>])(https?://[^\s<|]*[^\s<|.,;:)])')
NEGRITO = re.compile(r"\*\*(.+?)\*\*")

# Do tamanho normal até o menor ainda confortável de ler, para tentar caber em uma página.
ESCALAS = (1.0, 0.97, 0.94, 0.91, 0.88)


def _texto(linha: str) -> str:
    linha = unicodedata.normalize("NFC", linha).translate(TROCAS)
    # As fontes padrão do PDF cobrem o português; emojis e afins sairiam como quadrados.
    linha = linha.encode("cp1252", "ignore").decode("cp1252")
    linha = escape(linha, {'"': "&quot;"})
    linha = LINK.sub(r'<a href="\2">\1</a>', linha)
    linha = URL.sub(r'<a href="\1">\1</a>', linha)
    return NEGRITO.sub(r"<b>\1</b>", linha)


def _estilos(e: float) -> dict[str, ParagraphStyle]:
    def estilo(nome, tamanho, fonte="Times-Roman", entrelinha=1.2, **kw):
        medidas = {k: v * e for k, v in kw.items() if k in ("spaceBefore", "spaceAfter")}
        return ParagraphStyle(
            nome, fontName=fonte, fontSize=tamanho * e, leading=tamanho * e * entrelinha, **{**kw, **medidas}
        )

    return {
        "nome": estilo("nome", 18, "Times-Bold", alignment=TA_CENTER, spaceAfter=2),
        "titulo": estilo("titulo", 12.5, alignment=TA_CENTER, spaceAfter=3),
        "contato": estilo("contato", 10.3, alignment=TA_CENTER),
        "secao": estilo("secao", 12.5, "Times-Bold", spaceBefore=9, keepWithNext=1),
        "cargo": estilo("cargo", 10.8, spaceBefore=3, spaceAfter=4, keepWithNext=1),
        "corpo": estilo("corpo", 10.8, alignment=TA_JUSTIFY, spaceAfter=4.5),
        "item": estilo("item", 10.8, alignment=TA_JUSTIFY, spaceAfter=2.5, leftIndent=12, bulletIndent=2),
    }


def _montar(texto: str, escala: float) -> list:
    st = _estilos(escala)
    blocos = []
    cabecalho = 0  # 1 = próxima linha é o título, 2 = linhas de contato
    for bruta in texto.splitlines():
        linha = bruta.strip()
        if not linha:
            continue
        if linha.startswith("### "):
            cabecalho = 0
            cargo, *resto = [p.strip() for p in linha[4:].split("|")]
            partes = [f"<b>{_texto(cargo.replace('**', ''))}</b>", *(_texto(p) for p in resto)]
            blocos.append(Paragraph(" | ".join(partes), st["cargo"]))
        elif linha.startswith("## "):
            cabecalho = 0
            blocos.append(Paragraph(_texto(linha[3:].upper()), st["secao"]))
            regua = HRFlowable(width="100%", thickness=0.7, color="black", spaceBefore=2, spaceAfter=6 * escala)
            regua.keepWithNext = 1
            blocos.append(regua)
        elif linha.startswith("# "):
            blocos.append(Paragraph(_texto(linha[2:]), st["nome"]))
            cabecalho = 1
        elif cabecalho:
            blocos.append(Paragraph(_texto(linha), st["titulo" if cabecalho == 1 else "contato"]))
            cabecalho = 2
        elif linha[:2] in ("- ", "* ", "• "):
            blocos.append(Paragraph(_texto(linha[2:]), st["item"], bulletText="•"))
        else:
            blocos.append(Paragraph(_texto(linha), st["corpo"]))
    return blocos


def gerar(texto: str, titulo: str, autor: str) -> bytes:
    """Gera o PDF; reduz um pouco a letra se isso fizer o currículo caber em uma página."""
    primeiro = None
    for escala in ESCALAS:
        saida = BytesIO()
        doc = SimpleDocTemplate(
            saida, pagesize=A4, title=titulo, author=autor,
            leftMargin=17 * mm, rightMargin=17 * mm, topMargin=13 * mm, bottomMargin=13 * mm,
        )
        doc.build(_montar(texto, escala))
        if doc.page == 1:
            return saida.getvalue()
        primeiro = primeiro or saida.getvalue()
    return primeiro
