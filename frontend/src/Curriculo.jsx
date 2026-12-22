import { useState } from 'react'
import { api, baixar } from './api.js'
import { Arquivo, Campo, EditorCurriculo } from './comum.jsx'

export default function Curriculo({ id, curriculos, avisar, recarregar, marcarAlterado }) {
  const novo = id === 'nova'
  const salvo = curriculos.find((c) => String(c.id) === id)
  const [c, setC] = useState(salvo || { titulo: '', conteudo: '', padrao: false, extras: '' })
  const [mudou, setMudou] = useState(false)
  const [ocupado, setOcupado] = useState(false)

  if (!novo && !salvo) return <p className="vazio">Este currículo não existe mais.</p>

  function mudar(campos) {
    setC((atual) => ({ ...atual, ...campos }))
    setMudou(true)
    marcarAlterado(true)
  }

  async function fazer(acao) {
    setOcupado(true)
    try {
      await acao()
    } catch (e) {
      avisar(e.message, true)
    } finally {
      setOcupado(false)
    }
  }

  async function salvar() {
    const { titulo, conteudo, padrao, extras } = c
    const r = await api(novo ? '/curriculos' : `/curriculos/${id}`, {
      method: novo ? 'POST' : 'PUT', corpo: { titulo, conteudo, extras, padrao: Boolean(padrao) },
    })
    setMudou(false)
    marcarAlterado(false)
    setC(r)
    await recarregar()
    return r
  }

  const aoEnviar = (e) => {
    e.preventDefault()
    fazer(async () => {
      const r = await salvar()
      avisar('Currículo salvo.')
      if (novo) location.hash = `#/curriculos/${r.id}`
    })
  }

  const apagar = () => {
    if (!confirm(`Apagar o currículo “${c.titulo}”? Não dá para desfazer.`)) return
    fazer(async () => {
      await api(`/curriculos/${id}`, { method: 'DELETE' })
      marcarAlterado(false)
      await recarregar()
      location.hash = '#/curriculos'
    })
  }

  return (
    <form onSubmit={aoEnviar}>
      <a className="voltar" href="#/curriculos">‹ Currículos</a>
      <h1>{novo ? 'Novo currículo' : c.titulo}</h1>
      <div className="grade">
        <Campo nome="Título" required maxLength={120} placeholder="Front-End" value={c.titulo}
          onChange={(e) => mudar({ titulo: e.target.value })} />
        <label className="marcar">
          <input type="checkbox" checked={Boolean(c.padrao)} disabled={Boolean(salvo?.padrao)}
            onChange={(e) => mudar({ padrao: e.target.checked })} />
          Usar como base das vagas novas
        </label>
        <EditorCurriculo value={c.conteudo} onChange={(e) => mudar({ conteudo: e.target.value })} />
        <Campo nome="Mais sobre você" rows={5} value={c.extras} onChange={(e) => mudar({ extras: e.target.value })}
          dica="O que você contou nas vagas fica aqui. Não sai no PDF; serve para reescrever o currículo quando ajudar." />
        {!novo && (
          <div className="campo largo anexo">
            <p>{c.arquivo_nome ? <>Original guardado: <b>{c.arquivo_nome}</b></> : 'Guarde também o arquivo original (PDF ou DOCX).'}</p>
            <div className="acoes">
              {c.arquivo_nome && (
                <button type="button" onClick={() => baixar(`/curriculos/${id}/arquivo`)}>Baixar original</button>
              )}
              <Arquivo aceita=".pdf,.docx" disabled={ocupado} aoEscolher={(arquivo) => fazer(async () => {
                const r = await api(`/curriculos/${id}/arquivo`, { method: 'PUT', arquivo })
                setC((atual) => ({ ...atual, arquivo_nome: r.arquivo_nome }))
                await recarregar()
                avisar('Arquivo original guardado.')
              })}>{c.arquivo_nome ? 'Trocar' : 'Escolher arquivo'}</Arquivo>
            </div>
          </div>
        )}
      </div>
      <div className="rodape">
        {!novo && <button type="button" className="perigo" disabled={ocupado} onClick={apagar}>Apagar</button>}
        {!novo && (
          <button type="button" disabled={ocupado || !c.conteudo.trim()} onClick={() => fazer(async () => {
            if (mudou) await salvar()
            baixar(`/curriculos/${id}/pdf`)
          })}>Baixar PDF</button>
        )}
        <button className="principal" disabled={ocupado || (!novo && !mudou)}>
          {novo || mudou ? 'Salvar currículo' : 'Salvo'}
        </button>
      </div>
    </form>
  )
}
