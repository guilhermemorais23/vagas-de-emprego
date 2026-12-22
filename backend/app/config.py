"""Configuração por variável de ambiente, com padrões que servem para uso pessoal."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]

NOME = os.getenv("CURRICULO_NOME", "Guilherme Morais")
BANCO = Path(os.getenv("CURRICULO_BANCO", RAIZ / "dados" / "vagas.db"))
PASTA_PDFS = Path(os.getenv("CURRICULO_PASTA", Path.home() / "Curriculos"))
FRONTEND = RAIZ / "frontend" / "dist"
