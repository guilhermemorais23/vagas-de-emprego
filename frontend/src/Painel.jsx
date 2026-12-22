import { STATUS, dataCurta } from './comum.jsx'

const SEMANAS = 8
const DIAS_SEM_RESPOSTA = 7
const COM_RESPOSTA = ['entrevista', 'oferta', 'recusada']

// "2026-12-22" vira meia-noite local; new Date(iso) usaria UTC e cairia no dia anterior.
const paraData = (iso) => {
  const [ano, mes, dia] = iso.split('-').map(Number)
  return new Date(ano, mes - 1, dia)
}
const somarDias = (data, dias) => new Date(data.getFullYear(), data.getMonth(), data.getDate() + dias)
const diasEntre = (inicio, fim) => Math.round((fim - inicio) / 86400000)
const diaMes = (data) => data.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' })

export function resumir(vagas, agora = new Date()) {
  const hoje = somarDias(agora, 0)
  const enviadas = vagas.filter((v) => v.status !== 'a_enviar')
  const respondidas = enviadas.filter((v) => COM_RESPOSTA.includes(v.status))
  const segunda = somarDias(hoje, -((hoje.getDay() + 6) % 7))
  const semanas = Array.from({ length: SEMANAS }, (_, i) => {
    const inicio = somarDias(segunda, (i - SEMANAS + 1) * 7)
    const fim = somarDias(inicio, 6)
    const total = enviadas.filter((v) => {
      const data = v.enviada_em && paraData(v.enviada_em)
      return data && data >= inicio && data <= fim
    }).length
    return { inicio, fim, total }
  })
  const paradas = enviadas
    .filter((v) => v.status === 'enviada' && v.enviada_em)
    .map((v) => ({ ...v, dias: diasEntre(paraData(v.enviada_em), hoje) }))
    .filter((v) => v.dias >= DIAS_SEM_RESPOSTA)
    .sort((a, b) => b.dias - a.dias)
  return { enviadas, respondidas, semanas, paradas }
}

export default function Painel({ vagas, verLista }) {
  if (!vagas.length) {
    return (
      <div className="painel inicio">
        <h1>Nenhuma candidatura ainda</h1>
        <p className="sub">Cadastre a primeira vaga e os números aparecem aqui.</p>
        <a className="botao principal" href="#/vagas/nova">Nova vaga</a>
      </div>
    )
  }

  const { enviadas, respondidas, semanas, paradas } = resumir(vagas)
  const contar = (status) => vagas.filter((v) => v.status === status).length
  const maiorSemana = Math.max(1, ...semanas.map((s) => s.total))
  const maiorStatus = Math.max(1, ...Object.keys(STATUS).map(contar))
  const taxa = enviadas.length ? Math.round((respondidas.length / enviadas.length) * 100) : null

  return (
    <div className="painel">
      <div className="topo">
        <div className="destaque">
          <strong>{enviadas.length}</strong>
          <h1>{enviadas.length === 1 ? 'candidatura enviada' : 'candidaturas enviadas'}</h1>
        </div>
        <a className="botao principal" href="#/vagas/nova">Nova vaga</a>
      </div>

      <dl className="numeros">
        <div><dt>Nesta semana</dt><dd>{semanas.at(-1).total}</dd></div>
        <div><dt>Com resposta</dt><dd>{respondidas.length}{taxa !== null && <small> {taxa}%</small>}</dd></div>
        <div><dt>Em entrevista</dt><dd>{contar('entrevista')}</dd></div>
        <div><dt>A enviar</dt><dd>{contar('a_enviar')}</dd></div>
      </dl>

      <div className="quadros">
        <section>
          <h2>Enviadas por semana</h2>
          <ol className="colunas">
            {semanas.map((s, i) => (
              <li key={s.inicio.getTime()} title={`${diaMes(s.inicio)} a ${diaMes(s.fim)}: ${s.total}`}>
                <b>{s.total || ''}</b>
                <i style={{ height: `${(s.total / maiorSemana) * 130}px` }} />
                <small>{i === SEMANAS - 1 ? 'Agora' : diaMes(s.inicio)}</small>
              </li>
            ))}
          </ol>
        </section>

        <section>
          <h2>Situação de todas as vagas</h2>
          <ul className="situacoes">
            {Object.entries(STATUS).map(([k, nome]) => (
              <li key={k}>
                <button onClick={() => verLista(k)}>
                  <span>{nome}</span>
                  <i><i style={{ width: `${(contar(k) / maiorStatus) * 100}%` }} /></i>
                  <b>{contar(k)}</b>
                </button>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <section>
        <h2>Sem resposta há {DIAS_SEM_RESPOSTA} dias ou mais</h2>
        {paradas.length ? (
          <ul className="lista paradas">
            {paradas.map((v) => (
              <li key={v.id}>
                <a href={`#/vagas/${v.id}`}>
                  <span><b>{v.empresa}</b> {v.vaga}</span>
                  <small>{v.dias} dias, enviada em {dataCurta(v.enviada_em)}</small>
                </a>
              </li>
            ))}
          </ul>
        ) : <p className="sub">Nenhuma por enquanto. Quando passar o prazo, a vaga aparece aqui para você cobrar retorno.</p>}
      </section>
    </div>
  )
}
