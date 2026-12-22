"""Lê um currículo em PDF e devolve o texto no formato do sistema (ver pdf.py).

PDF não guarda parágrafos nem títulos, só linhas soltas; a estrutura aqui é deduzida e serve de
ponto de partida. O arquivo original fica sempre guardado junto.
"""
import re
import threading

import pypdfium2 as pdfium

from . import config

TRAVA = threading.Lock()  # o PDFium não aceita uso simultâneo

SECOES = re.compile(
    r"^(resumo|objetivo|perfil|sobre( mim)?|experi[êe]ncias?|forma[çc][ãa]o|educa[çc][ãa]o|escolaridade|habilidades|"
    r"compet[êe]ncias|conhecimentos|tecnologias|projetos|idiomas|cursos|certifica[çc][õo]es|contatos?|summary|"
    r"experience|education|skills|languages|projects|certifications)"
    r"( (profissional|profissionais|acad[êe]mica|t[ée]cnic[oa]s?|e idiomas|complementares|pessoais|work))?:?$", re.I)
ROTULO = re.compile(r"^([A-ZÀ-Ú][^:.|]{1,45}):\s+(?=\S)")
TOPICO = re.compile(r"^[•●▪◦‣∙·*–-]\s*(?=\S)")
DATA = re.compile(r"\b(19|20)\d{2}\b|\batual\b|\bpresente\b", re.I)


def _secao(linha: str) -> bool:
    letras = [c for c in linha if c.isalpha()]
    maiuscula = len(letras) > 3 and all(c.isupper() for c in letras) and len(linha) <= 50 and "|" not in linha
    return maiuscula or bool(SECOES.match(linha))


def _linhas(texto: pdfium.PdfTextPage) -> list[str]:
    """Remonta as linhas pela posição na página; a ordem de leitura é a do próprio PDF."""
    linhas = []
    anterior = None
    for i in range(texto.count_rects()):
        esq, base, dir_, topo = texto.get_rect(i)
        trecho = texto.get_text_bounded(esq, base, dir_, topo).replace("\r\n", " ")
        if not trecho.strip():
            continue
        trecho = re.sub("[\ufffe\x02\xad]", "-", trecho)
        if anterior:
            _, base_ant, dir_ant, topo_ant = anterior
            altura = min(topo - base, topo_ant - base_ant)
            mesma_linha = min(topo, topo_ant) - max(base, base_ant) > altura * 0.5
            if mesma_linha and esq >= dir_ant - 2:
                espaco = " " if esq - dir_ant > (topo - base) * 0.12 else ""
                linhas[-1] += espaco + trecho
                anterior = (esq, base, dir_, topo)
                continue
        linhas.append(trecho)
        anterior = (esq, base, dir_, topo)
    return linhas


def extrair(conteudo: bytes) -> str:
    with TRAVA, pdfium.PdfDocument(conteudo) as documento:
        return "\n".join(linha for pagina in documento for linha in _linhas(pagina.get_textpage()))


def estruturar(bruto: str) -> str:
    linhas = [re.sub(r"\s+", " ", linha).replace(" º", "º").strip() for linha in bruto.splitlines()]
    linhas = [linha for linha in linhas if linha]
    if not linhas:
        return ""
    largura = max(len(linha) for linha in linhas)
    saida = [f"# {linhas[0]}"]
    no_corpo = pode_continuar = False
    for anterior, linha in zip(linhas, linhas[1:]):
        if _secao(linha):
            titulo = linha.rstrip(":")
            saida += ["", f"## {titulo.capitalize() if titulo.isupper() else titulo}"]
            no_corpo, pode_continuar = True, False
        elif not no_corpo:
            saida.append(linha)
        elif TOPICO.match(linha):
            saida.append("- " + TOPICO.sub("", linha))
            pode_continuar = True
        elif linha.count("|") and DATA.search(linha) and len(linha) < 120:
            saida.append(f"### {linha}")
            pode_continuar = False
        elif pode_continuar and _continua(anterior, linha, largura):
            saida[-1] += f" {linha}"
        else:
            saida.append(ROTULO.sub(r"**\1:** ", linha))
            pode_continuar = True
    return "\n".join(saida)


def _continua(anterior: str, linha: str, largura: int) -> bool:
    if linha[0].islower():
        return True
    if len(anterior) < largura * 0.7 or ROTULO.match(linha):
        return False
    return not (anterior.endswith(".") and linha[0].isupper())


def titulo_do_arquivo(nome: str) -> str:
    """'Curriculo_Guilherme_Morais_fullstack (1).pdf' vira 'Fullstack'."""
    titulo = re.sub(r"[_\-.]+", " ", nome.rsplit(".", 1)[0])
    titulo = re.sub(r"\(\d+\)", " ", titulo)
    sobras = "|".join(map(re.escape, config.NOME.split()))
    titulo = re.sub(rf"\b(curr[íi]culo|curriculum|cv|{sobras})\b", " ", titulo, flags=re.I)
    titulo = " ".join(titulo.split())[:100]
    return titulo[:1].upper() + titulo[1:] or "Currículo"
