# agentes-discord

Bot de Discord com dois agentes de organização pessoal, ligados ao Google Calendar:

- **#uni**: gestor de calendário (aulas, testes, entregas).
- **#natação**: contador de horas das aulas de natação e revisão mensal do pagamento.

Responde a slash commands. As perguntas em linguagem natural (Gemini) estão em desenvolvimento; os comandos funcionam sem IA.

## Requisitos

- Python 3.12
- Uma aplicação de bot no [Discord Developer Portal](https://discord.com/developers/applications)
- Um projeto no [Google Cloud](https://console.cloud.google.com) com a Google Calendar API ativa
- Uma chave da API Gemini ([Google AI Studio](https://aistudio.google.com)), para a fase de linguagem natural

## Instalação

PowerShell:

```powershell
git clone https://github.com/BarbosaAfonso/agentes-discord.git
cd agentes-discord
py -V:3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Linux:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Configuração

### 1. Variáveis de ambiente

Copia `.env.example` para `.env` e preenche:

| Variável | Descrição |
| --- | --- |
| `DISCORD_TOKEN` | Token do bot (Developer Portal → Bot → Reset Token) |
| `GUILD_ID` | ID do servidor Discord |
| `UNI_CHANNEL_ID` | ID do canal `#uni` |
| `NATACAO_CHANNEL_ID` | ID do canal `#natação` |
| `OWNER_ID` | O teu ID de utilizador; só ele pode usar os comandos |
| `GOOGLE_CALENDAR_ID` | `primary` para o calendário principal |
| `GOOGLE_CREDENTIALS_FILE` | Caminho do `credentials.json` (por omissão, na raiz) |
| `GOOGLE_TOKEN_FILE` | Caminho do `token.json` (por omissão, na raiz) |
| `TIMEZONE` | `Europe/Lisbon` |
| `GEMINI_API_KEY` | Chave da API Gemini |

Os IDs copiam-se no Discord com o Modo de programador ativo (clique direito → Copiar ID).

O `.env`, o `credentials.json` e o `token.json` estão no `.gitignore` e nunca devem ir para o repositório.

### 2. Bot no Discord

1. No Developer Portal, cria a aplicação e o bot.
2. Em OAuth2 → URL Generator, escolhe os scopes `bot` e `applications.commands` e as permissões View Channels, Send Messages e Read Message History.
3. Abre o URL gerado e adiciona o bot ao servidor.

### 3. Credenciais Google

1. No Google Cloud, ativa a **Google Calendar API**.
2. Configura o ecrã de consentimento OAuth e adiciona a tua conta como utilizador de teste.
3. Cria um ID de cliente OAuth do tipo **App para computador** e guarda o JSON como `credentials.json` na raiz do projeto.
4. Gera o token (abre o browser para fazeres login):

```powershell
.\.venv\Scripts\python.exe scripts\authorize_google.py
```

Com a app em modo *Testing*, o token expira ao fim de 7 dias e é preciso repetir este passo. Publicar a app (*In production*) evita isso.

## Arrancar o bot

```powershell
.\.venv\Scripts\python.exe -m bot.main
```

Para parar, `Ctrl+C` na janela onde está a correr.

## Comandos

Só o `OWNER_ID` pode usar os comandos, e cada um só funciona no canal respetivo.

### #uni

| Comando | Descrição |
| --- | --- |
| `/hoje` | Agenda de hoje, com aviso de conflitos |
| `/semana [data]` | Agenda de segunda a domingo da semana atual (ou da semana de `data`) |
| `/criar titulo data inicio fim [local]` | Cria um evento; se chocar com outro, pede confirmação |

### #natação

| Comando | Descrição |
| --- | --- |
| `/horas [mes]` | Horas do mês (`12`, `12/2026` ou `dezembro`), sem feriados nacionais nem aulas canceladas, e o que se deve a cada substituto |
| `/cancelar data [bloco]` | Acrescenta ` CANCELADA` ao título das aulas desse dia (ou só do bloco 1 ou 2) |
| `/subst data nome [bloco]` | Acrescenta ` SUBST: nome` ao título; a aula conta nas horas e fica na lista a pagar ao substituto |

As datas aceitam `DD/MM`, `DD/MM/AAAA`, `hoje` e `amanhã`.

## Testes

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Licença

MIT
