import { useEffect, useState } from 'react'
import { api } from './api.js'
import { Campo } from './comum.jsx'

export default function ColarVaga({ principal, avisar, recarregar, marcarAlterado }) {
  const [vaga, setVaga] = useState({ texto: '', empresa: '', link: '' })
  const [segundos, setSegundos] = useState(null)
  const trabalhando = segundos !== null

  useEffect(() => {
    if (!trabalhando) return
    const relogio = setInterval(() => setSegundos((s) => s + 1), 1000)
    return () => clearInterval(relogio)
  }, [trabalhando])

  const ligar = (campo) => ({
    value: vaga[campo],
    onChange: (e) => {
      const valor = e.target.value
      setVaga((atual) => ({ ...atual, [campo]: valor }))
      marcarAlterado(true)
    },
  })

  async function enviar(e) {
    e.preventDefault()
    setSegundos(0)
    try {
      const salva = await api('/candidaturas/adaptar', { method: 'POST', corpo: vaga })
      marcarAlterado(false)
      await recarregar()
      avisar(salva.aviso_pdf || 'Currículo reescrito e os 2 PDFs salvos no PC.', Boolean(salva.aviso_pdf))
      location.hash = `#/vagas/${salva.id}`
    } catch (erro) {
      avisar(erro.message, true)
      setSegundos(null)
    }
  }

  if (!principal?.conteudo) {
    return (
      <div className="painel inicio">
        <h1>Falta o seu currículo</h1>
        <p className="sub">Importe o PDF do seu currículo. É ele que o sistema adapta para cada vaga.</p>
        <a className="botao principal" href="#/curriculos">Ir para Currículos</a>
      </div>
    )
  }

  if (trabalhando) {
    return (
      <div className="espera" role="status">
        <div className="roda" />
        <h1>Reescrevendo seu currículo</h1>
        <p className="sub">Pode levar um ou dois minutos. Deixe esta tela aberta.</p>
        <small aria-hidden="true">{segundos} s</small>
      </div>
    )
  }

  return (
    <form onSubmit={enviar}>
      <a className="voltar" href="#/vagas">‹ Candidaturas</a>
      <h1>Nova vaga</h1>
      <p className="sub">Cole a vaga e o sistema adapta o currículo “{principal.titulo}”, cadastra tudo e gera os 2 PDFs.</p>
      <div className="grade">
        <Campo nome="Texto da vaga" rows={14} required minLength={40} maxLength={30000}
          placeholder="Cole aqui a descrição completa, com os requisitos" {...ligar('texto')} />
        <Campo nome="Empresa" maxLength={120} dica="Só se o texto não disser." {...ligar('empresa')} />
        <Campo nome="Link da vaga" type="url" placeholder="https://" dica="Opcional." {...ligar('link')} />
      </div>
      <div className="rodape">
        <a className="botao" href="#/vagas/manual">Preencher na mão</a>
        <button className="principal">Reescrever meu currículo</button>
      </div>
    </form>
  )
}
