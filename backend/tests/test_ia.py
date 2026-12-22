import json
import subprocess

import pytest
from fastapi.testclient import TestClient

from app import config, ia
from app.main import app

BASE = """# Fulano de Tal
Dev Full Stack
fulano@exemplo.com | (11) 90000-0000

## Experiência
### Dev | Empresa | 2024 a atual
- Reduzi em 16% o tempo de resposta."""
RESPOSTA = {
    "empresa": "Acme", "vaga": "Dev Back-End", "area": "Back-End", "requisitos": "Node\nGo",
    "curriculo": BASE.replace("Dev Full Stack", "Dev Back-End").replace("90000-0000", "91111-1111"),
    "faltando": ["Go"],
}
VAGA = {"texto": "Vaga de desenvolvedor back-end na Acme, pedimos Node e Go."}


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "BANCO", tmp_path / "t.db")
    monkeypatch.setattr(config, "PASTA_PDFS", tmp_path / "pdfs")
    monkeypatch.setattr(ia, "encontrar_claude", lambda: "claude")
    with TestClient(app) as cliente:
        yield cliente


@pytest.fixture
def claude(monkeypatch):
    """Troca o Claude por uma resposta fixa e guarda como ele foi chamado."""
    chamadas = []

    def instalar(resultado=RESPOSTA, erro=False, codigo=0):
        texto = resultado if isinstance(resultado, str) else json.dumps(resultado)

        def run(comando, **kw):
            chamadas.append((comando, kw))
            return subprocess.CompletedProcess(comando, codigo, json.dumps({"result": texto, "is_error": erro}), "")

        monkeypatch.setattr(subprocess, "run", run)
        return chamadas

    return instalar


def com_base(api):
    api.post("/api/curriculos", json={"titulo": "Base", "conteudo": BASE})


def test_cola_a_vaga_e_sai_tudo_pronto(api, claude, monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    com_base(api)
    chamadas = claude("```json\n" + json.dumps(RESPOSTA) + "\n```")
    r = api.post("/api/candidaturas/adaptar", json=VAGA | {"link": "https://acme.com/v"})
    assert r.status_code == 201, r.text
    c = r.json()
    assert (c["empresa"], c["vaga"], c["link"]) == ("Acme", "Dev Back-End", "https://acme.com/v")
    assert "Dev Back-End\n" in c["conteudo"] and "90000-0000" in c["conteudo"]  # contato vem do original
    assert "Go" in c["observacoes"] and "números" not in c["observacoes"]
    assert len(list(config.PASTA_PDFS.rglob("*.pdf"))) == 2
    comando, kw = chamadas[0]
    assert comando[comando.index("--tools") + 1] == ""
    assert VAGA["texto"] in kw["input"] and VAGA["texto"] not in " ".join(comando)
    assert "CLAUDECODE" not in kw["env"]


def test_avisa_numero_que_nao_estava_no_original(api, claude):
    com_base(api)
    claude(RESPOSTA | {"curriculo": RESPOSTA["curriculo"].replace("16%", "60%")})
    assert "60%" in api.post("/api/candidaturas/adaptar", json=VAGA).json()["observacoes"]


@pytest.mark.parametrize("resposta", [
    {"resultado": "não sei"}, {"resultado": "limite atingido", "erro": True}, {"codigo": 1},
    {"resultado": RESPOSTA | {"curriculo": "vazio"}},
])
def test_falha_nao_cadastra_nada_e_libera_a_proxima(api, claude, resposta):
    com_base(api)
    claude(**resposta)
    assert api.post("/api/candidaturas/adaptar", json=VAGA).status_code == 502
    assert api.get("/api/candidaturas").json() == []
    claude()
    assert api.post("/api/candidaturas/adaptar", json=VAGA).status_code == 201


def test_sem_curriculo_ou_vaga_curta(api, claude):
    chamadas = claude()
    assert api.post("/api/candidaturas/adaptar", json=VAGA).status_code == 400
    com_base(api)
    assert api.post("/api/candidaturas/adaptar", json={"texto": "oi"}).status_code == 422
    assert not chamadas
