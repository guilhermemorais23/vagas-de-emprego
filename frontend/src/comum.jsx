import { useId } from 'react'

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
