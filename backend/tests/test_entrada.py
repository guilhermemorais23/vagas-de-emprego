import json
import os
import time

import pytest

from app import config, db, entrada
from app.main import abrir_candidatura, listar_candidaturas, listar_curriculos, receber

VAGA = {"empresa": "Acme", "vaga": "Dev", "area": "Fullstack", "conteudo": "# Fulano\nDev", "requisitos": "React"}


@pytest.fixture
def pasta(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "BANCO", tmp_path / "t.db")
    monkeypatch.setattr(config, "PASTA_PDFS", tmp_path / "pdfs")
    db.iniciar()
    (tmp_path / "entrada").mkdir()
    return tmp_path / "entrada"


def enviar(pasta, dados, nome="a.json"):
    (pasta / nome).write_text(json.dumps(dados), encoding="utf-8")
    entrada.processar(pasta, receber)


def test_vaga_entra_sozinha_com_os_dois_pdfs(pasta):
    enviar(pasta, VAGA)
    assert [c["empresa"] for c in listar_candidaturas()] == ["Acme"]
    assert len(list(config.PASTA_PDFS.rglob("*.pdf"))) == 2
    assert not list(pasta.glob("*.json")) and len(list((pasta / "importados").iterdir())) == 1


def test_reenviar_atualiza_sem_mexer_na_situacao(pasta):
    enviar(pasta, VAGA | {"status": "entrevista"})
    enviar(pasta, {"empresa": "ACME", "vaga": "dev", "conteudo": "# Novo\nDev"})
    (c,) = listar_candidaturas()
    c = abrir_candidatura(c["id"])
    assert (c["status"], c["requisitos"], c["conteudo"]) == ("entrevista", "React", "# Novo\nDev")


def test_curriculo_entra_e_reenviar_nao_duplica(pasta):
    enviar(pasta, {"titulo": "Front", "conteudo": "a"})
    enviar(pasta, {"titulo": "Front", "conteudo": "b"})
    assert [c["conteudo"] for c in listar_curriculos()] == ["b"]


def test_pdf_aberto_tenta_de_novo_sem_duplicar(pasta, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr("pathlib.Path.write_bytes", lambda *_: (_ for _ in ()).throw(PermissionError()))
        enviar(pasta, VAGA)
    assert (pasta / "a.json").exists()
    entrada.processar(pasta, receber)
    assert not (pasta / "a.json").exists() and len(listar_candidaturas()) == 1


@pytest.mark.parametrize("texto", ["{quebrado", "[]", '{"empresa": "", "vaga": "x"}'])
def test_arquivo_ruim_espera_copia_e_depois_e_separado(pasta, texto):
    ruim = pasta / "ruim.json"
    ruim.write_text(texto)
    entrada.processar(pasta, receber)
    assert ruim.exists()
    velho = time.time() - 60
    os.utime(ruim, (velho, velho))
    entrada.processar(pasta, receber)
    assert not ruim.exists() and len(list((pasta / "com-erro").iterdir())) == 1
