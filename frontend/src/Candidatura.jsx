import { useEffect, useState } from 'react'
import { api, baixar } from './api.js'
import { Arquivo, Campo, ContarMais, EditorCurriculo, Espera, STATUS } from './comum.jsx'

const VAZIA = {
  empresa: '', vaga: '', area: '', link: '', requisitos: '', observacoes: '',
  status: 'a_enviar', enviada_em: null, conteudo: '',
}

export default function Candidatura({ id, base, avisar, recarregar, marcarAlterado }) {
  const nova = id === 'nova'
  const [c, setC] = useState(nova ? { ...VAZIA, conteudo: base } : null)
  const [mudou, setMudou] = useState(false)
  const [ocupado, setOcupado] = useState(false)
  const [mais, setMais] = useState({ contado: '', guardar: true })
  const [reescrevendo, setReescrevendo] = useState(false)

  useEffect(() => {
    if (!nova) api(`/candidaturas/${id}`).then(setC, (e) => avisar(e.message, true))
  }, [id, nova, avisar])

  function sujo(valor) {
    setMudou(valor)
    marcarAlterado(valor)
  }

  const ligar = (campo) => ({
    value: c[campo] ?? '',
    onChange: (e) => {
      const valor = e.target.value || (campo === 'enviada_em' ? null : '')
      setC((atual) => ({ ...atual, [campo]: valor }))
      sujo(true)
    },
  })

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
    const salva = await api(nova ? '/candidaturas' : `/candidaturas/${id}`, { method: nova ? 'POST' : 'PUT', corpo: c })
    sujo(false)
    setC(salva)
    await recarregar()
    return salva
  }

  const aoEnviar = (e) => {
    e.preventDefault()
    fazer(async () => {
      const salva = await salvar()
      avisar('Vaga salva.')
      if (nova) location.hash = `#/vagas/${salva.id}`
    })
  }

  // Os PDFs sempre saem com o que está na tela.
  const comSalvo = (acao) => () => fazer(async () => {
    if (mudou) await salvar()
    await acao()
  })

  const salvarNoPc = comSalvo(async () => {
    const r = await api(`/candidaturas/${id}/salvar-no-pc`, { method: 'POST' })
    avisar(`Os 2 PDFs estão no PC, em ${r.pasta}`)
  })

  const contarMais = comSalvo(async () => {
    setReescrevendo(true)
    try {
      const salva = await api(`/candidaturas/${id}/contar-mais`, { method: 'POST', corpo: mais })
      setC(salva)
      setMais({ ...mais, contado: '' })
      marcarAlterado(false)
      await recarregar()
      avisar(salva.aviso_pdf || 'Currículo reescrito e os 2 PDFs atualizados no PC.', Boolean(salva.aviso_pdf))
    } finally {
      setReescrevendo(false)
    }
  })

  const apagar = () => {
    if (!confirm(`Apagar a vaga da ${c.empresa}? Não dá para desfazer.`)) return
    fazer(async () => {
      await api(`/candidaturas/${id}`, { method: 'DELETE' })
      marcarAlterado(false)
      await recarregar()
      location.hash = '#/vagas'
    })
  }

  if (!c) return <p className="vazio">Carregando…</p>
  if (reescrevendo) return <Espera />

  return (
    <form onSubmit={aoEnviar}>
      <a className="voltar" href="#/vagas">‹ Candidaturas</a>
      <h1>{nova ? 'Nova vaga' : c.empresa}</h1>
      {!nova && <p className="sub">{c.vaga}</p>}

      {!nova && (
        <section className="pdfs">
          <h2>Os dois PDFs</h2>
          {[['generico', 'Para enviar', c.nome_generico], ['especifico', 'Para guardar', c.nome_especifico]].map(
            ([tipo, rotulo, nome]) => (
              <div className="pdf" key={tipo}>
                <div><small>{rotulo}</small><b>{nome}</b></div>
                <button type="button" disabled={ocupado}
                  onClick={comSalvo(() => baixar(`/candidaturas/${id}/pdf/${tipo}`))}>Baixar</button>
              </div>
            ))}
          <div className="acoes">
            <button type="button" className="principal" disabled={ocupado} onClick={salvarNoPc}>
              Salvar os 2 na pasta do PC
            </button>
            {!mudou && (c.conteudo || c.arquivo_nome) && (
              <a className="botao" target="_blank" rel="noreferrer"
                href={`/api/candidaturas/${id}/pdf/generico?ver=1`}>Ver PDF</a>
            )}
          </div>
          <small>O “para enviar” substitui o anterior de mesmo nome. O “para guardar” fica um por vaga.</small>
        </section>
      )}

      {!nova && !c.arquivo_nome && (
        <section className="pdfs">
          <h2>Esqueceu de contar algo?</h2>
          <ContarMais nome="Escreva do seu jeito, e o currículo desta vaga é reescrito com isso" {...mais}
            aoMudar={(campos) => {
              setMais((atual) => ({ ...atual, ...campos }))
              marcarAlterado(true)
            }} />
          <div className="acoes">
            <button type="button" className="principal" disabled={ocupado} onClick={contarMais}>
              {mais.contado.trim() ? 'Reescrever com isso' : 'Reescrever de novo'}
            </button>
          </div>
        </section>
      )}

      <div className="grade">
        <Campo nome="Empresa" required maxLength={120} {...ligar('empresa')} />
        <Campo nome="Vaga" required maxLength={160} placeholder="Desenvolvedor Full Stack Júnior" {...ligar('vaga')} />
        <Campo nome="Área" maxLength={60} placeholder="Fullstack"
          dica="Entra no nome do PDF que você envia." {...ligar('area')} />
        <Campo nome="Link da vaga" type="url" placeholder="https://" {...ligar('link')} />
        <Campo nome="Situação" {...ligar('status')}>
          {Object.entries(STATUS).map(([k, nome]) => <option key={k} value={k}>{nome}</option>)}
        </Campo>
        <Campo nome="Enviada em" type="date" {...ligar('enviada_em')} />
        <Campo nome="Requisitos da vaga" rows={6} {...ligar('requisitos')} />
        <Campo nome="Observações" rows={3} {...ligar('observacoes')} />
        {c.arquivo_nome ? (
          <div className="campo largo anexo">
            <p>Usando o PDF anexado: <b>{c.arquivo_nome}</b></p>
            <button type="button" disabled={ocupado} onClick={comSalvo(async () => {
              setC(await api(`/candidaturas/${id}/arquivo`, { method: 'DELETE' }))
            })}>Remover e usar o texto</button>
          </div>
        ) : (
          <>
            <EditorCurriculo {...ligar('conteudo')}
              dica={nova && base ? 'Começa com uma cópia do seu currículo base. Adapte para a vaga.' : undefined} />
            {!nova && (
              <div className="campo largo anexo">
                <p>Já tem o PDF pronto? Anexe e ele sai com os dois nomes.</p>
                <Arquivo aceita=".pdf" disabled={ocupado} aoEscolher={(arquivo) => comSalvo(async () => {
                  setC(await api(`/candidaturas/${id}/arquivo`, { method: 'PUT', arquivo }))
                })()}>Anexar PDF</Arquivo>
              </div>
            )}
          </>
        )}
      </div>

      <div className="rodape">
        {!nova && <button type="button" className="perigo" disabled={ocupado} onClick={apagar}>Apagar</button>}
        <button className="principal" disabled={ocupado || (!nova && !mudou)}>
          {nova || mudou ? 'Salvar vaga' : 'Salvo'}
        </button>
      </div>
    </form>
  )
}
