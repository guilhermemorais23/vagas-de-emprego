import { useCallback, useEffect, useState } from 'react'
import { api } from './api.js'
import Candidatura from './Candidatura.jsx'
import ColarVaga from './ColarVaga.jsx'
import Curriculo from './Curriculo.jsx'
import Painel from './Painel.jsx'
import { Arquivo, STATUS, dataCurta } from './comum.jsx'

// Endereço no formato #/vagas/12, para o botão voltar do celular funcionar.
function lerRota() {
  const [, aba, id] = location.hash.split('/')
  return { aba: ['vagas', 'curriculos'].includes(aba) ? aba : 'painel', id: id || null }
}

let alterado = false
const marcarAlterado = (valor) => { alterado = valor }

export default function App() {
  const [rota, setRota] = useState(lerRota)
  const [vagas, setVagas] = useState(null)
  const [curriculos, setCurriculos] = useState(null)
  const [aviso, setAviso] = useState(null)
  const [status, setStatus] = useState('')

  const avisar = useCallback((texto, erro = false) => setAviso({ texto, erro }), [])

  const recarregar = useCallback(async () => {
    try {
      const [v, c] = await Promise.all([api('/candidaturas'), api('/curriculos')])
      setVagas(v)
      setCurriculos(c)
    } catch (e) {
      avisar(e.message, true)
    }
  }, [avisar])

  // Vagas podem chegar sozinhas pela caixa de entrada: a lista se atualiza com a tela aberta.
  useEffect(() => {
    recarregar()
    const atualizar = () => { if (!document.hidden) recarregar() }
    const relogio = setInterval(atualizar, 10000)
    document.addEventListener('visibilitychange', atualizar)
    return () => {
      clearInterval(relogio)
      document.removeEventListener('visibilitychange', atualizar)
    }
  }, [recarregar])

  useEffect(() => {
    let atual = location.hash
    const mudou = () => {
      if (location.hash === atual) return
      if (alterado && !confirm('Sair sem salvar o que você mudou?')) {
        history.pushState(null, '', atual || '#/painel')
        return
      }
      alterado = false
      atual = location.hash
      setRota(lerRota())
      window.scrollTo(0, 0)
    }
    const fechar = (e) => { if (alterado) e.preventDefault() }
    addEventListener('hashchange', mudou)
    addEventListener('beforeunload', fechar)
    return () => {
      removeEventListener('hashchange', mudou)
      removeEventListener('beforeunload', fechar)
    }
  }, [])

  useEffect(() => {
    if (!aviso || aviso.erro) return
    const t = setTimeout(() => setAviso(null), 5000)
    return () => clearTimeout(t)
  }, [aviso])

  async function importar(arquivo) {
    try {
      if (/\.pdf$/i.test(arquivo.name)) {
        const novo = await api('/curriculos/importar-pdf', { method: 'POST', arquivo })
        await recarregar()
        avisar(novo.conteudo
          ? `Currículo “${novo.titulo}” importado. Confira o texto.`
          : 'PDF guardado, mas ele é uma imagem e não deu para ler o texto.', !novo.conteudo)
        location.hash = `#/curriculos/${novo.id}`
        return
      }
      let dados
      try {
        dados = JSON.parse(await arquivo.text())
      } catch {
        throw new Error('Escolha um currículo em PDF ou um arquivo .json do sistema.')
      }
      const ehVaga = Boolean(dados?.vaga)
      const salvo = await api(ehVaga ? '/candidaturas' : '/curriculos', { method: 'POST', corpo: dados })
      await recarregar()
      avisar(ehVaga ? `Vaga da ${salvo.empresa} importada.` : `Currículo “${salvo.titulo}” importado.`)
      location.hash = `#/${ehVaga ? 'vagas' : 'curriculos'}/${salvo.id}`
    } catch (e) {
      avisar(e.message, true)
    }
  }

  function verLista(situacao) {
    setStatus(situacao)
    location.hash = '#/vagas'
  }

  const pronto = vagas && curriculos
  const painel = rota.aba === 'painel'
  const principal = curriculos?.find((c) => c.padrao)
  const comuns = { avisar, recarregar, marcarAlterado }

  return (
    <div className={painel ? 'app inteiro' : rota.id ? 'app aberto' : 'app'}>
      <header>
        <strong>Minhas vagas</strong>
        <nav>
          <a href="#/painel" aria-current={rota.aba === 'painel' ? 'page' : undefined}>Painel</a>
          <a href="#/vagas" aria-current={rota.aba === 'vagas' ? 'page' : undefined}>Candidaturas</a>
          <a href="#/curriculos" aria-current={rota.aba === 'curriculos' ? 'page' : undefined}>Currículos</a>
        </nav>
      </header>

      {!painel && <aside>
        <div className="acoes">
          <a className="botao principal" href={`#/${rota.aba}/nova`}>
            {rota.aba === 'vagas' ? 'Nova vaga' : 'Novo currículo'}
          </a>
          <Arquivo aceita={rota.aba === 'vagas' ? '.json' : '.pdf,.json'} aoEscolher={importar}>
            {rota.aba === 'vagas' ? 'Importar' : 'Importar PDF'}
          </Arquivo>
        </div>
        {pronto && (rota.aba === 'vagas'
          ? <ListaVagas vagas={vagas} atual={rota.id} status={status} setStatus={setStatus} />
          : <ListaCurriculos curriculos={curriculos} atual={rota.id} />)}
      </aside>}

      <main>
        {pronto && painel && <Painel vagas={vagas} verLista={verLista} />}
        {pronto && rota.id === 'nova' && rota.aba === 'vagas' && <ColarVaga principal={principal} {...comuns} />}
        {pronto && rota.id && rota.id !== 'nova' && rota.aba === 'vagas' && (
          <Candidatura key={rota.id} id={rota.id === 'manual' ? 'nova' : rota.id} base={principal?.conteudo || ''} {...comuns} />
        )}
        {pronto && rota.id && rota.aba === 'curriculos' && (
          <Curriculo key={rota.id} id={rota.id} curriculos={curriculos} {...comuns} />
        )}
        {!painel && !rota.id && <p className="vazio">Escolha um item da lista ou crie um novo.</p>}
      </main>

      {aviso && (
        <div className={aviso.erro ? 'aviso erro' : 'aviso'} role={aviso.erro ? 'alert' : 'status'}>
          <span>{aviso.texto}</span>
          <button onClick={() => setAviso(null)} aria-label="Fechar aviso">✕</button>
        </div>
      )}
    </div>
  )
}

function ListaVagas({ vagas, atual, status, setStatus }) {
  const [busca, setBusca] = useState('')
  if (!vagas.length) return <p className="vazio">Nenhuma vaga ainda. Crie uma ou importe o arquivo da vaga.</p>
  const filtradas = vagas.filter((v) =>
    (!status || v.status === status) &&
    `${v.empresa} ${v.vaga} ${v.area}`.toLowerCase().includes(busca.toLowerCase()))
  return (
    <>
      <div className="filtros">
        <input type="search" placeholder="Buscar empresa ou vaga" aria-label="Buscar empresa ou vaga"
          value={busca} onChange={(e) => setBusca(e.target.value)} />
        <select aria-label="Filtrar por situação" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">Todas ({vagas.length})</option>
          {Object.entries(STATUS).map(([k, nome]) => (
            <option key={k} value={k}>{nome} ({vagas.filter((v) => v.status === k).length})</option>
          ))}
        </select>
      </div>
      <ul className="lista">
        {filtradas.map((v) => (
          <li key={v.id}>
            <a href={`#/vagas/${v.id}`} aria-current={atual === String(v.id) ? 'true' : undefined}>
              <b>{v.empresa}</b>
              <span>{v.vaga}</span>
              <small>
                <i className={`marca ${v.status}`} />{STATUS[v.status]}
                {v.enviada_em && ` · ${dataCurta(v.enviada_em)}`}
              </small>
            </a>
          </li>
        ))}
      </ul>
      {!filtradas.length && <p className="vazio">Nenhuma vaga com esse filtro.</p>}
    </>
  )
}

function ListaCurriculos({ curriculos, atual }) {
  if (!curriculos.length) return <p className="vazio">Nenhum currículo ainda. O primeiro vira a base das vagas novas.</p>
  return (
    <ul className="lista">
      {curriculos.map((c) => (
        <li key={c.id}>
          <a href={`#/curriculos/${c.id}`} aria-current={atual === String(c.id) ? 'true' : undefined}>
            <b>{c.titulo}</b>
            <small>{c.padrao ? 'Base das vagas novas' : c.arquivo_nome || 'Outra versão'}</small>
          </a>
        </li>
      ))}
    </ul>
  )
}
