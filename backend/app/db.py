"""Banco SQLite. Os PDFs enviados ficam no próprio banco: um arquivo só para guardar."""
import sqlite3
from contextlib import contextmanager

from . import config

ESQUEMA = """
CREATE TABLE IF NOT EXISTS curriculos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    conteudo TEXT NOT NULL DEFAULT '',
    padrao INTEGER NOT NULL DEFAULT 0,
    arquivo BLOB,
    arquivo_nome TEXT,
    criado_em TEXT NOT NULL DEFAULT (datetime('now')),
    atualizado_em TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS candidaturas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    empresa TEXT NOT NULL,
    vaga TEXT NOT NULL,
    area TEXT NOT NULL DEFAULT '',
    link TEXT NOT NULL DEFAULT '',
    requisitos TEXT NOT NULL DEFAULT '',
    observacoes TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'a_enviar',
    enviada_em TEXT,
    conteudo TEXT NOT NULL DEFAULT '',
    arquivo BLOB,
    arquivo_nome TEXT,
    criado_em TEXT NOT NULL DEFAULT (datetime('now')),
    atualizado_em TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


# Colunas criadas depois da primeira versão, para bancos que já existem.
NOVAS_COLUNAS = {
    "curriculos": {"extras": "TEXT NOT NULL DEFAULT ''"},
    "candidaturas": {"texto_vaga": "TEXT NOT NULL DEFAULT ''"},
}


def iniciar():
    config.BANCO.parent.mkdir(parents=True, exist_ok=True)
    with conectar() as con:
        con.executescript(ESQUEMA)
        for tabela, colunas in NOVAS_COLUNAS.items():
            existentes = {c["name"] for c in con.execute(f"PRAGMA table_info({tabela})")}
            for nome, tipo in colunas.items():
                if nome not in existentes:
                    con.execute(f"ALTER TABLE {tabela} ADD COLUMN {nome} {tipo}")


@contextmanager
def conectar():
    con = sqlite3.connect(config.BANCO)
    con.row_factory = sqlite3.Row
    try:
        with con:
            yield con
    finally:
        con.close()
