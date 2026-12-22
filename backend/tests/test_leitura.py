from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen.canvas import Canvas

from app import config, leitura, pdf
from app.main import app

TEXTO = """# Fulano de Tal
Desenvolvedor Júnior
João Pessoa, PB | fulano@exemplo.com

## Resumo profissional
Desenvolvedor com foco em front-end e experiência em aplicações web, construindo interfaces com React e Next.js em TypeScript, com integração de APIs REST e trabalho em equipe.

## Experiência profissional
### Desenvolvedor | Empresa | 02/2024 a atual
- Criação de telas em React com integração de serviços internos e correção de falhas críticas em produção no sistema.
**Dados:** PostgreSQL, MySQL"""


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "BANCO", tmp_path / "t.db")
    with TestClient(app) as cliente:
        yield cliente


def importar(api, conteudo, nome="Curriculo_Guilherme_Morais_fullstack (1).pdf"):
    return api.post("/api/curriculos/importar-pdf", files={"arquivo": (nome, conteudo)})


def test_ida_e_volta_mantem_estrutura(api):
    original = pdf.gerar(TEXTO, "t", "a")
    r = importar(api, original)
    assert r.status_code == 201
    assert r.json()["conteudo"] == TEXTO
    assert r.json()["titulo"] == "Fullstack"
    assert api.get(f"/api/curriculos/{r.json()['id']}/arquivo").content == original
    assert importar(api, original).json()["titulo"] == "Fullstack (2)"


def test_pdf_ruim_ou_sem_texto(api):
    assert importar(api, b"%PDF-1.4 quebrado").status_code == 400
    assert api.get("/api/curriculos").json() == []
    em_branco = BytesIO()
    folha = Canvas(em_branco)
    folha.rect(50, 50, 200, 200)  # como um PDF escaneado: tem desenho, não tem texto
    folha.save()
    r = importar(api, em_branco.getvalue())
    assert (r.status_code, r.json()["conteudo"]) == (201, "")


@pytest.mark.parametrize("nome,titulo", [
    ("Curriculo_Guilherme_Morais (1).pdf", "Currículo"),
    ("curriculo-guilherme-morais-node_react_v2.pdf", "Node react v2"),
])
def test_titulo_do_arquivo(nome, titulo):
    assert leitura.titulo_do_arquivo(nome) == titulo
