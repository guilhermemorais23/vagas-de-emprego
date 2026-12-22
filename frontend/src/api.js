export async function api(caminho, { corpo, arquivo, ...opcoes } = {}) {
  if (arquivo) {
    opcoes.body = new FormData()
    opcoes.body.append('arquivo', arquivo)
  } else if (corpo) {
    opcoes.body = JSON.stringify(corpo)
    opcoes.headers = { 'Content-Type': 'application/json' }
  }
  let resposta
  try {
    resposta = await fetch(`/api${caminho}`, opcoes)
  } catch {
    throw new Error('Sem conexão com o sistema. Veja se ele está aberto no PC.')
  }
  if (resposta.status === 204) return null
  const dados = await resposta.json().catch(() => ({}))
  if (resposta.ok) return dados
  if (typeof dados.detail === 'string') throw new Error(dados.detail)
  const campos = (dados.detail || []).map((e) => e.loc.at(-1)).join(', ')
  throw new Error(campos ? `Confira o preenchimento de: ${campos}.` : 'Algo deu errado. Tente de novo.')
}

export function baixar(caminho) {
  const a = document.createElement('a')
  a.href = `/api${caminho}`
  a.download = ''
  a.click()
}
