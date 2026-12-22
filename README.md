# Vagas de emprego

Sistema pessoal para guardar currículos e candidaturas. Cada vaga gera o mesmo currículo em dois PDFs:

| Para que serve | Nome do arquivo |
| --- | --- |
| Enviar para a empresa | `Curriculo Guilherme Morais Fullstack.pdf` |
| Guardar no seu arquivo | `Curriculo Guilherme Morais - Empresa - Vaga.pdf` |

O **Painel** mostra quantas candidaturas você já enviou, o ritmo por semana, a situação de cada uma e as que estão sem resposta há 7 dias ou mais.

O botão **Salvar os 2 na pasta do PC** grava em `Curriculos`, dentro da sua pasta de usuário.
O de enviar substitui o anterior de mesmo nome; o de guardar fica um por vaga.

## Reescrever o currículo para uma vaga

Em **Nova vaga**, cole o texto da vaga e clique em **Reescrever meu currículo**. O sistema parte do currículo
principal, que deve ser o mais completo, e deixa só o que a vaga pede, com as palavras-chave dela. Depois cadastra a vaga e grava os dois PDFs. O que a vaga pede e não está no seu currículo vai para as observações.

Lembrou de algo depois? Abra a candidatura, escreva em **Esqueceu de contar algo?** e clique em **Reescrever com isso**.
O que você marcar para lembrar fica em **Mais sobre você**, no currículo principal, e vale para as próximas vagas.

Isso usa o [Claude Code](https://claude.com/claude-code) instalado e logado no PC, dentro do limite da sua conta.

## Como abrir

Precisa de Python 3.10+ e Node 20.19+ (ou 22.12+).

- **Windows:** dois cliques em `iniciar.bat`
- **Linux e Mac:** `./iniciar.sh`

O terminal mostra o endereço do PC e o do celular (no mesmo Wi-Fi). Como não tem login,
qualquer pessoa na mesma rede consegue abrir: use só em rede de confiança e não publique na internet.

## Seus dados

Vagas, currículos e anexos ficam em `dados/vagas.db`. Esse arquivo não vai para o GitHub:
para fazer backup, copie-o com o sistema fechado.

## Importar

Em **Currículos**, o botão **Importar PDF** cria um currículo a partir do seu PDF: guarda o original e
lê o texto para você editar. Confira o texto, porque a divisão em seções é deduzida.

O sistema também aceita um `.json` de vaga ou de currículo:

```json
{ "empresa": "", "vaga": "", "area": "Fullstack", "link": "", "requisitos": "", "conteudo": "# Nome..." }
```

```json
{ "titulo": "Front-End", "padrao": true, "conteudo": "# Nome..." }
```

Para automatizar, deixe o `.json` em `dados/entrada`: o sistema cadastra sozinho em segundos e, se for
uma vaga, já grava os dois PDFs na pasta do PC. Reenviar a mesma empresa e vaga atualiza a que existe.

## Configuração opcional

| Variável | Padrão |
| --- | --- |
| `CURRICULO_NOME` | `Guilherme Morais` |
| `CURRICULO_PASTA` | `Curriculos` na pasta do usuário |
| `CURRICULO_BANCO` | `dados/vagas.db` |
| `CURRICULO_PORTA` | `8000` |
| `CURRICULO_MODELO` | `sonnet` |
| `CURRICULO_CLAUDE` | caminho do Claude Code, se ele não for achado sozinho |

## Desenvolvimento

```sh
cd backend && pip install -r requirements-dev.txt && pytest
cd backend && uvicorn app.main:app --reload    # API
cd frontend && npm run dev                      # tela, com atualização automática
```
