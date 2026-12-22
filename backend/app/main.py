from contextlib import asynccontextmanager
from datetime import date
from typing import Literal
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import config, db, entrada, ia, leitura, nomes, pdf

LIMITE_ARQUIVO = 10 * 1024 * 1024
TIPOS = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@asynccontextmanager
async def ciclo(_app):
    db.iniciar()
    parar = entrada.vigiar(config.BANCO.parent / "entrada", receber)
    yield
    parar.set()


app = FastAPI(title="Vagas de emprego", lifespan=ciclo)


class Curriculo(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    titulo: str = Field(min_length=1, max_length=120)
    conteudo: str = ""
    padrao: bool = False
    extras: str | None = None  # None mantém o que já estava guardado


class Candidatura(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    empresa: str = Field(min_length=1, max_length=120)
    vaga: str = Field(min_length=1, max_length=160)
    area: str = Field(default="", max_length=60)
    link: str = Field(default="", pattern=r"^(https?://\S+)?$")
    requisitos: str = ""
    observacoes: str = ""
    status: Literal["a_enviar", "enviada", "entrevista", "oferta", "recusada"] = "a_enviar"
    enviada_em: date | None = None
    conteudo: str = ""


# ---------- apoio ----------

def buscar(con, tabela: str, id: int):
    linha = con.execute(f"SELECT * FROM {tabela} WHERE id = ?", (id,)).fetchone()
    if linha is None:
        raise HTTPException(404, "Não encontrado.")
    return linha


def sem_arquivo(linha) -> dict:
    dados = dict(linha)
    dados.pop("arquivo", None)
    return dados


def nome_especifico(con, c) -> str:
    """Duas candidaturas para a mesma vaga não podem apagar o PDF uma da outra."""
    nome = nomes.especifico(c["empresa"], c["vaga"])
    anteriores = con.execute("SELECT empresa, vaga FROM candidaturas WHERE id < ?", (c["id"],))
    repetido = any(nomes.especifico(a["empresa"], a["vaga"]).lower() == nome.lower() for a in anteriores)
    return nomes.especifico(c["empresa"], c["vaga"], c["id"]) if repetido else nome


def ver_candidatura(con, id: int) -> dict:
    linha = buscar(con, "candidaturas", id)
    return sem_arquivo(linha) | {
        "nome_generico": nomes.generico(linha["area"]),
        "nome_especifico": nome_especifico(con, linha),
    }


def bytes_do_pdf(linha, titulo: str) -> bytes:
    if linha["arquivo"]:
        return linha["arquivo"]
    if not linha["conteudo"].strip():
        raise HTTPException(400, "Escreva o currículo ou anexe um PDF antes de gerar.")
    return pdf.gerar(linha["conteudo"], titulo, config.NOME)


def resposta_arquivo(conteudo: bytes, nome: str, tipo: str, ver: bool = False) -> Response:
    modo = "inline" if ver else "attachment"
    return Response(conteudo, media_type=tipo, headers={
        "Content-Disposition": f"{modo}; filename*=UTF-8''{quote(nome)}",
        "Cache-Control": "no-store",
    })


async def ler_arquivo(arquivo: UploadFile, aceitos: tuple[str, ...]) -> tuple[bytes, str]:
    nome = arquivo.filename or ""
    extensao = nome.rsplit(".", 1)[-1].lower()
    conteudo = await arquivo.read(LIMITE_ARQUIVO + 1)
    if len(conteudo) > LIMITE_ARQUIVO:
        raise HTTPException(413, "O arquivo passa de 10 MB.")
    assinatura = {"pdf": b"%PDF-", "docx": b"PK"}.get(extensao)
    if extensao not in aceitos or not conteudo.startswith(assinatura):
        raise HTTPException(400, f"Envie um arquivo {' ou '.join(aceitos).upper()}.")
    return conteudo, nome


# ---------- currículos base ----------

@app.get("/api/curriculos")
def listar_curriculos():
    with db.conectar() as con:
        return [sem_arquivo(c) for c in con.execute("SELECT * FROM curriculos ORDER BY padrao DESC, titulo")]


def gravar_curriculo(dados: Curriculo, id: int | None = None):
    with db.conectar() as con:
        if id is None:
            existe = con.execute("SELECT 1 FROM curriculos").fetchone()
            padrao = dados.padrao or not existe  # o primeiro já vira o principal
            id = con.execute(
                "INSERT INTO curriculos (titulo, conteudo, padrao, extras) VALUES (?, ?, ?, ?)",
                (dados.titulo, dados.conteudo, padrao, dados.extras or ""),
            ).lastrowid
        else:
            padrao = dados.padrao or bool(buscar(con, "curriculos", id)["padrao"])
            con.execute(
                "UPDATE curriculos SET titulo = ?, conteudo = ?, padrao = ?, extras = COALESCE(?, extras), "
                "atualizado_em = datetime('now') WHERE id = ?",
                (dados.titulo, dados.conteudo, padrao, dados.extras, id),
            )
        if padrao:
            con.execute("UPDATE curriculos SET padrao = 0 WHERE id <> ?", (id,))
        return sem_arquivo(buscar(con, "curriculos", id))


@app.post("/api/curriculos", status_code=201)
def criar_curriculo(dados: Curriculo):
    return gravar_curriculo(dados)


@app.post("/api/curriculos/importar-pdf", status_code=201)
async def importar_pdf(arquivo: UploadFile):
    conteudo, nome = await ler_arquivo(arquivo, ("pdf",))
    try:
        texto = await run_in_threadpool(lambda: leitura.estruturar(leitura.extrair(conteudo)))
    except Exception:  # com senha, danificado ou fora do padrão
        raise HTTPException(400, "Não consegui ler esse PDF. Veja se ele abre normalmente e não tem senha.")
    base = titulo = leitura.titulo_do_arquivo(nome)
    usados = {c["titulo"].lower() for c in listar_curriculos()}
    numero = 2
    while titulo.lower() in usados:
        titulo, numero = f"{base} ({numero})", numero + 1
    novo = gravar_curriculo(Curriculo(titulo=titulo, conteudo=texto))
    with db.conectar() as con:
        con.execute("UPDATE curriculos SET arquivo = ?, arquivo_nome = ? WHERE id = ?", (conteudo, nome, novo["id"]))
        return sem_arquivo(buscar(con, "curriculos", novo["id"]))


@app.put("/api/curriculos/{id}")
def editar_curriculo(id: int, dados: Curriculo):
    return gravar_curriculo(dados, id)


@app.delete("/api/curriculos/{id}", status_code=204)
def apagar_curriculo(id: int):
    with db.conectar() as con:
        era_padrao = buscar(con, "curriculos", id)["padrao"]
        con.execute("DELETE FROM curriculos WHERE id = ?", (id,))
        if era_padrao:
            con.execute("UPDATE curriculos SET padrao = 1 WHERE id = (SELECT MIN(id) FROM curriculos)")


@app.get("/api/curriculos/{id}/pdf")
def pdf_curriculo(id: int, ver: bool = False):
    with db.conectar() as con:
        c = buscar(con, "curriculos", id)
    if not c["conteudo"].strip():
        raise HTTPException(400, "Este currículo ainda não tem texto.")
    nome = nomes.generico(c["titulo"])
    return resposta_arquivo(pdf.gerar(c["conteudo"], nome[:-4], config.NOME), nome, TIPOS["pdf"], ver)


@app.get("/api/curriculos/{id}/arquivo")
def baixar_original(id: int):
    with db.conectar() as con:
        c = buscar(con, "curriculos", id)
    if not c["arquivo"]:
        raise HTTPException(404, "Nenhum arquivo original guardado.")
    return resposta_arquivo(c["arquivo"], c["arquivo_nome"], TIPOS[c["arquivo_nome"].rsplit(".", 1)[-1].lower()])


@app.put("/api/curriculos/{id}/arquivo")
async def guardar_original(id: int, arquivo: UploadFile):
    conteudo, nome = await ler_arquivo(arquivo, ("pdf", "docx"))
    with db.conectar() as con:
        buscar(con, "curriculos", id)
        con.execute("UPDATE curriculos SET arquivo = ?, arquivo_nome = ? WHERE id = ?", (conteudo, nome, id))
        return sem_arquivo(buscar(con, "curriculos", id))


# ---------- candidaturas ----------

@app.get("/api/candidaturas")
def listar_candidaturas():
    with db.conectar() as con:
        return [dict(c) for c in con.execute(
            "SELECT id, empresa, vaga, area, status, enviada_em, criado_em FROM candidaturas ORDER BY id DESC"
        )]


@app.get("/api/candidaturas/{id}")
def abrir_candidatura(id: int):
    with db.conectar() as con:
        return ver_candidatura(con, id)


def gravar_candidatura(dados: Candidatura, id: int | None = None):
    if dados.status != "a_enviar" and dados.enviada_em is None:
        dados.enviada_em = date.today()
    campos = dados.model_dump(mode="json")
    with db.conectar() as con:
        if id is None:
            id = con.execute(
                f"INSERT INTO candidaturas ({', '.join(campos)}) VALUES ({', '.join('?' * len(campos))})",
                tuple(campos.values()),
            ).lastrowid
        else:
            buscar(con, "candidaturas", id)
            con.execute(
                f"UPDATE candidaturas SET {', '.join(f'{c} = ?' for c in campos)}, "
                "atualizado_em = datetime('now') WHERE id = ?", (*campos.values(), id),
            )
        return ver_candidatura(con, id)


@app.post("/api/candidaturas", status_code=201)
def criar_candidatura(dados: Candidatura):
    return gravar_candidatura(dados)


class Contado(BaseModel):
    """O que a pessoa lembrou de contar; guardar=True vale também para as próximas vagas."""
    model_config = ConfigDict(str_strip_whitespace=True)
    contado: str = Field(default="", max_length=5000)
    guardar: bool = True


class VagaColada(Contado):
    texto: str = Field(min_length=40, max_length=30000)
    empresa: str = Field(default="", max_length=120)
    link: str = Field(default="", pattern=r"^(https?://\S+)?$")


def curriculo_principal() -> dict | None:
    return next((c for c in listar_curriculos() if c["padrao"]), None)


def reescrever(curriculo: str, vaga: str, dados: Contado) -> tuple[ia.Adaptacao, list[str]]:
    principal = curriculo_principal()
    guardado = principal["extras"] if principal else ""
    try:
        resultado = ia.adaptar(curriculo, vaga, f"{guardado}\n{dados.contado}")
    except ia.ErroIA as erro:
        raise HTTPException(502, str(erro))
    if principal and dados.guardar and dados.contado and dados.contado not in guardado:
        with db.conectar() as con:
            con.execute("UPDATE curriculos SET extras = ? WHERE id = ?",
                        (f"{guardado}\n{dados.contado}".strip(), principal["id"]))
    return resultado


def com_pdfs(salva: dict) -> dict:
    try:
        salvar_no_pc(salva["id"])
    except HTTPException as erro:  # a vaga já está salva; só o arquivo ficou para depois
        return salva | {"aviso_pdf": erro.detail}
    return salva


@app.post("/api/candidaturas/adaptar", status_code=201)
def adaptar_vaga(dados: VagaColada):
    """Lê a vaga colada, reescreve o currículo principal, cadastra tudo e grava os dois PDFs."""
    base = curriculo_principal()
    if not base or not base["conteudo"].strip():
        raise HTTPException(400, "Importe seu currículo na aba Currículos antes de reescrever.")
    novo, avisos = reescrever(base["conteudo"], dados.texto, dados)
    salva = gravar_candidatura(Candidatura(
        empresa=(dados.empresa or novo.empresa or "Empresa não informada")[:120], vaga=novo.vaga[:160],
        area=novo.area[:60], link=dados.link, requisitos=novo.requisitos,
        observacoes="\n".join(avisos), conteudo=novo.curriculo,
    ))
    with db.conectar() as con:
        con.execute("UPDATE candidaturas SET texto_vaga = ? WHERE id = ?", (dados.texto, salva["id"]))
        salva = ver_candidatura(con, salva["id"])
    return com_pdfs(salva)


@app.post("/api/candidaturas/{id}/contar-mais")
def contar_mais(id: int, dados: Contado):
    """Reescreve o currículo desta vaga com o que a pessoa esqueceu de contar."""
    if not dados.contado:
        raise HTTPException(400, "Escreva o que você quer acrescentar.")
    with db.conectar() as con:
        c = ver_candidatura(con, id)
    if c["arquivo_nome"]:
        raise HTTPException(400, "Esta vaga usa um PDF anexado. Remova o anexo para reescrever o texto.")
    curriculo = c["conteudo"] or (curriculo_principal() or {}).get("conteudo", "")
    if not curriculo.strip():
        raise HTTPException(400, "Esta vaga ainda não tem currículo.")
    vaga = c["texto_vaga"] or f"{c['vaga']} na empresa {c['empresa']}\n{c['requisitos']}"
    novo, avisos = reescrever(curriculo, vaga, dados)
    # Troca só os avisos automáticos; o que a pessoa anotou continua.
    anotacoes = [linha for linha in c["observacoes"].splitlines() if not linha.startswith(ia.INICIO_AVISOS)]
    with db.conectar() as con:
        con.execute(
            "UPDATE candidaturas SET conteudo = ?, observacoes = ?, atualizado_em = datetime('now') WHERE id = ?",
            (novo.curriculo, "\n".join([*anotacoes, *avisos]).strip(), id),
        )
        salva = ver_candidatura(con, id)
    return com_pdfs(salva)


@app.put("/api/candidaturas/{id}")
def editar_candidatura(id: int, dados: Candidatura):
    return gravar_candidatura(dados, id)


@app.delete("/api/candidaturas/{id}", status_code=204)
def apagar_candidatura(id: int):
    with db.conectar() as con:
        buscar(con, "candidaturas", id)
        con.execute("DELETE FROM candidaturas WHERE id = ?", (id,))


@app.put("/api/candidaturas/{id}/arquivo")
async def anexar_pdf(id: int, arquivo: UploadFile):
    conteudo, nome = await ler_arquivo(arquivo, ("pdf",))
    with db.conectar() as con:
        buscar(con, "candidaturas", id)
        con.execute("UPDATE candidaturas SET arquivo = ?, arquivo_nome = ? WHERE id = ?", (conteudo, nome, id))
        return ver_candidatura(con, id)


@app.delete("/api/candidaturas/{id}/arquivo")
def remover_pdf(id: int):
    with db.conectar() as con:
        buscar(con, "candidaturas", id)
        con.execute("UPDATE candidaturas SET arquivo = NULL, arquivo_nome = NULL WHERE id = ?", (id,))
        return ver_candidatura(con, id)


@app.get("/api/candidaturas/{id}/pdf/{tipo}")
def baixar_pdf(id: int, tipo: Literal["generico", "especifico"], ver: bool = False):
    with db.conectar() as con:
        c = buscar(con, "candidaturas", id)
        generico, especifico = nomes.generico(c["area"]), nome_especifico(con, c)
    # O título interno do PDF é sempre o genérico, para a empresa não ver o nome de arquivo.
    conteudo = bytes_do_pdf(c, generico[:-4])
    return resposta_arquivo(conteudo, generico if tipo == "generico" else especifico, TIPOS["pdf"], ver)


@app.post("/api/candidaturas/{id}/salvar-no-pc")
def salvar_no_pc(id: int):
    """Grava os dois PDFs no computador; o genérico substitui o anterior."""
    with db.conectar() as con:
        c = buscar(con, "candidaturas", id)
        generico, especifico = nomes.generico(c["area"]), nome_especifico(con, c)
    conteudo = bytes_do_pdf(c, generico[:-4])
    destinos = [config.PASTA_PDFS / "Por vaga" / especifico, config.PASTA_PDFS / "Para enviar" / generico]
    for destino in destinos:
        try:
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(conteudo)
        except PermissionError:
            raise HTTPException(409, f"Feche o arquivo “{destino.name}” e tente de novo: ele está aberto no PC.")
        except OSError as erro:
            raise HTTPException(500, f"Não consegui gravar em {destino.parent}: {erro.strerror}.")
    return {"pasta": str(config.PASTA_PDFS), "arquivos": [str(d) for d in destinos]}


# ---------- caixa de entrada ----------

def receber(dados: dict):
    if not isinstance(dados, dict):
        raise ValueError("o arquivo precisa ter um único objeto")
    if "vaga" not in dados:
        novo = Curriculo(**dados)
        with db.conectar() as con:
            atual = next((c for c in con.execute("SELECT id, titulo FROM curriculos")
                          if c["titulo"].lower() == novo.titulo.lower()), None)
        gravar_curriculo(novo, atual and atual["id"])
        return
    nova = Candidatura(**dados)
    with db.conectar() as con:
        chave = (nova.empresa.lower(), nova.vaga.lower())
        atual = next((dict(c) for c in con.execute("SELECT * FROM candidaturas ORDER BY id DESC")
                      if (c["empresa"].lower(), c["vaga"].lower()) == chave), None)
    if atual:
        nova = Candidatura(**{c: atual[c] for c in Candidatura.model_fields} | nova.model_dump(exclude_unset=True))
    salva = gravar_candidatura(nova, atual and atual["id"])
    if salva["conteudo"] or salva["arquivo_nome"]:
        try:
            salvar_no_pc(salva["id"])
        except HTTPException as erro:
            # A vaga já está salva; o arquivo volta para a fila até o PDF aberto ser fechado.
            raise RuntimeError(erro.detail) from erro


if config.FRONTEND.is_dir():
    app.mount("/", StaticFiles(directory=config.FRONTEND, html=True))
