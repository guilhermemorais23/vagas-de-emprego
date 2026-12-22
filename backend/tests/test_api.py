import pytest
from fastapi.testclient import TestClient

from app import config, nomes, pdf
from app.main import app

TEXTO = "# Fulano\nDev\nfulano@exemplo.com\n## Resumo\nTexto com **negrito** & <tag> 🚀\n### Dev | Empresa | 2024\n- Item"
VAGA = {"empresa": "Acme", "vaga": "Dev Fullstack", "area": "Fullstack", "requisitos": "React", "conteudo": TEXTO}


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "BANCO", tmp_path / "t.db")
    monkeypatch.setattr(config, "PASTA_PDFS", tmp_path / "pdfs")
    with TestClient(app) as cliente:
        yield cliente


def nova(api, **extra):
    r = api.post("/api/candidaturas", json=VAGA | extra)
    assert r.status_code == 201, r.text
    return r.json()


def test_dois_pdfs_mesmo_conteudo_nomes_diferentes(api):
    c = nova(api)
    assert c["nome_generico"] == "Curriculo Guilherme Morais Fullstack.pdf"
    assert c["nome_especifico"] == "Curriculo Guilherme Morais - Acme - Dev Fullstack.pdf"
    for tipo in ("generico", "especifico"):
        r = api.get(f"/api/candidaturas/{c['id']}/pdf/{tipo}")
        assert r.content.startswith(b"%PDF-")
        assert "attachment" in r.headers["content-disposition"]


def test_salvar_no_pc_substitui_generico_e_mantem_especificos(api):
    a, b = nova(api), nova(api, empresa="Beta", conteudo=TEXTO + "\n- Outro")
    for c in (a, b):
        assert api.post(f"/api/candidaturas/{c['id']}/salvar-no-pc").status_code == 200
    enviar = list((config.PASTA_PDFS / "Para enviar").iterdir())
    assert [p.name for p in enviar] == ["Curriculo Guilherme Morais Fullstack.pdf"]
    beta = config.PASTA_PDFS / "Por vaga" / b["nome_especifico"]
    assert enviar[0].read_bytes() == beta.read_bytes()
    assert len(list(beta.parent.iterdir())) == 2


def test_mesma_vaga_duas_vezes_nao_sobrescreve(api):
    a, b = nova(api), nova(api, empresa="ACME")
    assert a["nome_especifico"].lower() != b["nome_especifico"].lower()


def test_pdf_aberto_no_windows_da_aviso(api, monkeypatch):
    c = nova(api)

    def travado(*_):
        raise PermissionError

    monkeypatch.setattr("pathlib.Path.write_bytes", travado)
    r = api.post(f"/api/candidaturas/{c['id']}/salvar-no-pc")
    assert r.status_code == 409 and "Feche o arquivo" in r.json()["detail"]


def test_pdf_anexado_tem_prioridade_e_pode_ser_removido(api):
    c = nova(api)
    url = f"/api/candidaturas/{c['id']}"
    r = api.put(f"{url}/arquivo", files={"arquivo": ("meu.pdf", b"%PDF-1.4 meu")})
    assert r.json()["arquivo_nome"] == "meu.pdf"
    assert api.get(f"{url}/pdf/generico").content == b"%PDF-1.4 meu"
    assert api.put(url, json=VAGA).json()["arquivo_nome"] == "meu.pdf"
    api.delete(f"{url}/arquivo")
    assert api.get(f"{url}/pdf/generico").content != b"%PDF-1.4 meu"
    assert api.put(f"{url}/arquivo", files={"arquivo": ("x.pdf", b"nada")}).status_code == 400


def test_sem_curriculo_nao_gera(api):
    c = nova(api, conteudo="")
    assert api.get(f"/api/candidaturas/{c['id']}/pdf/generico").status_code == 400


def test_validacao_status_e_exclusao(api):
    assert api.post("/api/candidaturas", json=VAGA | {"empresa": "  "}).status_code == 422
    assert api.post("/api/candidaturas", json=VAGA | {"link": "javascript:alert(1)"}).status_code == 422
    c = nova(api)
    assert c["enviada_em"] is None
    r = api.put(f"/api/candidaturas/{c['id']}", json=VAGA | {"status": "enviada"})
    assert r.json()["enviada_em"]
    assert api.delete(f"/api/candidaturas/{c['id']}").status_code == 204
    assert api.get("/api/candidaturas").json() == []


def test_sempre_ha_um_curriculo_principal(api):
    a = api.post("/api/curriculos", json={"titulo": "Front", "conteudo": TEXTO}).json()
    b = api.post("/api/curriculos", json={"titulo": "Full", "padrao": True}).json()
    assert a["padrao"] == 1
    assert [c["id"] for c in api.get("/api/curriculos").json() if c["padrao"]] == [b["id"]]
    api.delete(f"/api/curriculos/{b['id']}")
    assert [c["id"] for c in api.get("/api/curriculos").json() if c["padrao"]] == [a["id"]]


def test_guarda_arquivo_original(api):
    c = api.post("/api/curriculos", json={"titulo": "Front"}).json()
    url = f"/api/curriculos/{c['id']}/arquivo"
    assert api.put(url, files={"arquivo": ("Currículo.pdf", b"%PDF-1.5 x")}).status_code == 200
    assert api.get(url).content == b"%PDF-1.5 x"


def test_nomes_validos_no_windows():
    assert nomes.especifico('A/B: "C"', "Dev | Front?") == "Curriculo Guilherme Morais - A B C - Dev Front.pdf"
    assert nomes.generico("") == "Curriculo Guilherme Morais.pdf"


@pytest.mark.parametrize("texto", ["só texto", "# <b>", "**a** [x](https://a.com/?a=1&b=2) https://b.com.", "### | |"])
def test_pdf_aguenta_texto_estranho(texto):
    assert pdf.gerar(texto, "t", "a").startswith(b"%PDF-")
