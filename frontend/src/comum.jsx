import { useEffect, useId, useState } from 'react'

export const STATUS = {
  a_enviar: 'A enviar',
  enviada: 'Enviada',
  entrevista: 'Entrevista',
  oferta: 'Oferta',
  recusada: 'Recusada',
}

export const dataCurta = (iso) => iso.slice(0, 10).split('-').reverse().slice(0, 2).join('/')

export function Campo({ nome, dica, children, ...props }) {
  const id = useId()
  const Tag = props.rows ? 'textarea' : children ? 'select' : 'input'
  return (
    <div className={props.rows ? 'campo largo' : 'campo'}>
      <label htmlFor={id}>{nome}</label>
      <Tag id={id} {...props}>{children}</Tag>
      {dica && <small>{dica}</small>}
    </div>
  )
}

export function Arquivo({ aceita, aoEscolher, children, disabled }) {
  return (
    <label className={disabled ? 'botao desligado' : 'botao'}>
      {children}
      <input type="file" accept={aceita} disabled={disabled} onChange={(e) => {
        const arquivo = e.target.files[0]
        e.target.value = ''
        if (arquivo) aoEscolher(arquivo)
      }} />
    </label>
  )
}

export function Espera() {
  const [segundos, setSegundos] = useState(0)
  useEffect(() => {
    const relogio = setInterval(() => setSegundos((s) => s + 1), 1000)
    return () => clearInterval(relogio)
  }, [])
  return (
    <div className="espera" role="status">
      <div className="roda" />
      <h1>Reescrevendo seu currículo</h1>
      <p className="sub">Pode levar um ou dois minutos. Deixe esta tela aberta.</p>
      <small aria-hidden="true">{segundos} s</small>
    </div>
  )
}

export function ContarMais({ nome, contado, guardar, aoMudar }) {
  return (
    <>
      <Campo nome={nome} rows={4} maxLength={5000} value={contado}
        placeholder="Ex.: na Nortec eu usava Jira e participava da daily"
        onChange={(e) => aoMudar({ contado: e.target.value })} />
      <label className="marcar largo">
        <input type="checkbox" checked={guardar} onChange={(e) => aoMudar({ guardar: e.target.checked })} />
        Lembrar disso nas próximas vagas
      </label>
    </>
  )
}

export function EditorCurriculo(props) {
  return (
    <>
      <Campo nome="Texto do currículo" rows={22} spellCheck {...props} />
      <details>
        <summary>Como formatar</summary>
        <pre>{`# Seu nome
Título profissional
Cidade | telefone | e-mail
## Nome da seção
### Cargo | Empresa | Período
Parágrafo com **negrito**
- item de lista`}</pre>
      </details>
    </>
  )
}
