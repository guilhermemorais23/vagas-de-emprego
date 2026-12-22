"""Nomes dos dois PDFs de cada candidatura."""
import re

from . import config

# Proibidos em nomes de arquivo no Windows.
PROIBIDOS = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')


def limpar(texto: str, limite: int = 60) -> str:
    texto = PROIBIDOS.sub(" ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto[:limite].strip(" .")


def generico(area: str) -> str:
    """O que vai para a empresa: 'Curriculo Guilherme Morais Fullstack.pdf'."""
    return " ".join(p for p in ("Curriculo", limpar(config.NOME), limpar(area)) if p) + ".pdf"


def especifico(empresa: str, vaga: str, numero: int | None = None) -> str:
    """O que fica guardado: 'Curriculo Guilherme Morais - Empresa - Vaga.pdf'."""
    partes = [f"Curriculo {limpar(config.NOME)}", limpar(empresa), limpar(vaga)]
    nome = " - ".join(p for p in partes if p)
    return f"{nome} ({numero}).pdf" if numero else f"{nome}.pdf"
